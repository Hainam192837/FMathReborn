import hashlib
import io
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from unittest import mock

import requests
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from judge.models import TelegramBackup
from judge.models.tests.util import create_user
from judge.utils import telegram
from judge.utils.locked_zip import lock

TOKEN = "123456:" + "x" * 35
FORM = {"bot_token": TOKEN, "chat_id": "42", "zip_password": "long-enough", "enabled": "on"}


def answer(result=None, code=None, description=""):
    body = {"ok": True, "result": result} if code is None else {"error_code": code, "description": description}
    return mock.Mock(json=lambda: body)


class LockedZipTestCase(SimpleTestCase):
    def test_file_is_the_one_that_other_programs_could_open(self):
        with mock.patch("judge.utils.locked_zip.os.urandom", return_value=b"0123456789abcdef"):
            file = lock("dump.sql.gz", b"The quick brown fox", "Mat-khau#2026", datetime(2026, 12, 25, 3, 0, 14))
        # libarchive 3.7.2 opened exactly this file with the password, and refused it with another one
        self.assertEqual(
            hashlib.sha256(file).hexdigest(), "aa162ef429ae963dbeafdf22196f3a0026cca1123c0fd6eaa8bf9830f4b1f8d4"
        )
        [entry] = zipfile.ZipFile(io.BytesIO(file)).infolist()
        self.assertEqual((entry.filename, entry.file_size), ("dump.sql.gz", 19))
        self.assertEqual(entry.date_time, (2026, 12, 25, 3, 0, 14))


class TelegramTestCase(SimpleTestCase):
    def test_errors_do_not_give_the_token_away(self):
        error = requests.ConnectionError(f"Max retries exceeded with url: /bot{TOKEN}/sendMessage")
        with mock.patch("judge.utils.telegram.requests.post", side_effect=error):
            with self.assertRaises(telegram.TelegramUnavailable) as caught:
                telegram.call(TOKEN, "sendMessage")
        self.assertNotIn(TOKEN, str(caught.exception))
        self.assertTrue(caught.exception.__suppress_context__)

    def test_lists_every_chat_once_and_the_latest_first(self):
        an = {"id": 1, "first_name": "An", "last_name": "Lê"}
        updates = [
            {"update_id": 1, "message": {"chat": an}},
            {"update_id": 2, "my_chat_member": {"chat": {"id": -2, "title": "Backups"}}},
            {"update_id": 3, "message": {"chat": an}},
        ]
        with mock.patch("judge.utils.telegram.requests.post", return_value=answer(updates)):
            chats = telegram.find_chats(TOKEN)
        self.assertEqual(chats, [{"id": "1", "name": "An Lê"}, {"id": "-2", "name": "Backups"}])


@mock.patch("judge.management.commands.send_dump.time.sleep")
@mock.patch("judge.utils.telegram.requests.post")
class SendDumpTestCase(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dump = Path(folder.name) / "fmath-20261225-030000-hang-ngay.sql.gz"
        self.dump.write_bytes(b"dump")
        TelegramBackup.objects.create(pk=1, **{**FORM, "enabled": True})

    def send(self, **options):
        call_command("send_dump", self.dump, stdout=io.StringIO(), **options)
        return TelegramBackup.load()

    def test_sends_a_zip_file_to_the_chat(self, post, sleep):
        post.return_value = answer({})
        backup = self.send()
        self.assertEqual(post.call_args.args, (f"https://api.telegram.org/bot{TOKEN}/sendDocument",))
        self.assertEqual(post.call_args.kwargs["data"]["chat_id"], "42")
        name, file, _ = post.call_args.kwargs["files"]["document"]
        self.assertEqual(name, "fmath-20261225-030000.zip")
        self.assertEqual(zipfile.ZipFile(io.BytesIO(file)).namelist(), ["fmath-20261225-030000.sql.gz"])
        self.assertEqual((backup.problem, backup.sent_on), ("", backup.tried_on))

    def test_sends_nothing_while_it_is_off(self, post, sleep):
        TelegramBackup.objects.update(enabled=False)
        self.send()
        post.assert_not_called()

    def test_tries_again_when_telegram_is_down(self, post, sleep):
        post.side_effect = [requests.Timeout, answer(code=502), answer({})]
        self.assertEqual(self.send().problem, "")
        self.assertEqual(sleep.call_count, 2)

    def test_says_what_is_wrong_and_does_not_insist(self, post, sleep):
        post.return_value = answer(code=403, description="Forbidden: bot was blocked by the user")
        with self.assertRaises(CommandError):
            self.send()
        sleep.assert_not_called()
        backup = TelegramBackup.load()
        self.assertTrue(backup.problem)
        self.assertIsNone(backup.sent_on)

    def test_tells_when_there_is_no_dump(self, post, sleep):
        post.return_value = answer({})
        self.assertIn("disk full", self.send(problem="disk full").problem)
        self.assertIn("disk full", post.call_args.kwargs["data"]["text"])


class TelegramBackupAdminTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.super_admin = create_user(username="backup_super_admin", is_superuser=True, is_staff=True)
        cls.super_admin.profile.super_admin = True
        cls.super_admin.profile.save()
        cls.superuser = create_user(username="backup_superuser", is_superuser=True, is_staff=True)
        cls.staff = create_user(username="backup_staff", is_staff=True, user_permissions=("change_miscconfig",))
        cls.page = reverse("admin:judge_telegrambackup_changelist")
        cls.find = reverse("admin:judge_telegrambackup_find_chat")

    def test_is_for_the_super_admin_only(self):
        for user in (self.staff, self.superuser):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.page).status_code, 403)
                self.assertEqual(self.client.post(self.page, FORM).status_code, 403)
                self.assertEqual(self.client.post(self.find, {"bot_token": TOKEN}).status_code, 403)
                self.assertEqual(TelegramBackup.load().bot_token, "")
                self.assertNotContains(self.client.get(reverse("admin:index")), f'href="{self.page}"')

    def test_cannot_be_turned_on_half_filled_in(self):
        self.client.force_login(self.super_admin)
        page = self.client.post(self.page, {**FORM, "zip_password": ""})
        self.assertIn("zip_password", page.context["adminform"].form.errors)
        saved = self.client.post(self.page, FORM)
        self.assertRedirects(saved, self.page)
        self.assertEqual(saved.wsgi_request.sensitive_post_parameters, ("bot_token", "zip_password"))
        self.assertTrue(TelegramBackup.load().enabled)
        self.assertNotContains(self.client.get(self.page), 'type="password"')

    def test_find_chat_explains_what_to_do(self):
        self.client.force_login(self.super_admin)
        with mock.patch("judge.utils.telegram.requests.post", return_value=answer([])):
            self.assertIn("problem", self.client.post(self.find, {"bot_token": TOKEN}).json())
        with mock.patch("judge.utils.telegram.requests.post") as post:
            self.assertIn("problem", self.client.post(self.find, {"bot_token": "../../x"}).json())
        post.assert_not_called()
