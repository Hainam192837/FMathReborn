import gzip
import os
import re
import stat
import tempfile
import zipfile
from datetime import timedelta
from io import BytesIO
from pathlib import Path
from shutil import which
from types import SimpleNamespace
from unittest import mock, skipUnless
from uuid import uuid4

from django.core import signing
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from judge import site_copy
from judge.admin.site_copy import SALT
from judge.models import SiteCopy
from judge.models.tests.util import create_user
from judge.tasks import make_site_copy
from judge.utils.tests.test_database import PASSWORD, create_owner

MIDNIGHT = 1_766_682_000  # 2025-12-26 00:00:00 in Vietnam


def page(name="changelist", *args):
    return reverse(f"admin:judge_sitecopy_{name}", args=args)


class FolderMixin:
    """A small site in a folder of its own."""

    def setUp(self):
        super().setUp()
        cache.clear()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name)
        self.root = self.top / "FMath/tmpdata/site-copies"
        for name, text in {
            "FMath/manage.py": "code",
            "FMath/tmath/secret_settings.py": "PASSWORD = 1",
            "FMath/tmpdata/logs/site.log": "log",
            "FMath/tmpdata/problems/sum/test.zip": "tests",
            "FMath/.git/HEAD": "ref",
            "FMath/.venv/bin/python3": "library",
            "FMath/node_modules/a/index.js": "library",
            "uploads/avatars/1.png": "picture",
            "server/fmath-web.service": "unit",
        }.items():
            (self.top / name).parent.mkdir(parents=True, exist_ok=True)
            (self.top / name).write_text(text)
        settings = override_settings(
            BASE_DIR=self.top / "FMath",
            MEDIA_ROOT=f"{self.top}/uploads/",
            SITE_COPY_ROOT=self.root,
            SITE_COPY_INTERNAL=None,
            DEFAULT_USER_TIME_ZONE="Asia/Ho_Chi_Minh",
        )
        for change in (settings, mock.patch.object(site_copy, "SERVER_FILES", (f"{self.top}/server/fmath-*",))):
            change.enable() if change is settings else change.start()
            self.addCleanup(change.disable if change is settings else change.stop)

    def make(self, *parts, report=lambda done, total: None):
        self.left_out = site_copy.make("fmath-test", parts, report)
        with zipfile.ZipFile(site_copy.get_file("fmath-test")) as archive:
            self.assertIsNone(archive.testzip())
            return {entry.filename.removeprefix("fmath-test/"): entry for entry in archive.infolist()}

    def read(self, name):
        with zipfile.ZipFile(site_copy.get_file("fmath-test")) as archive:
            return archive.read(f"fmath-test/{name}")


class MakeTestCase(FolderMixin, SimpleTestCase):
    def test_the_code_with_what_git_ignores(self):
        files = {name for name in self.make() if not name.endswith("/")}
        unit = f"server{self.top}/server/fmath-web.service"
        self.assertEqual(
            files, {"FMath/manage.py", "FMath/tmath/secret_settings.py", "FMath/tmpdata/logs/site.log", unit}
        )
        self.assertEqual(self.read("FMath/tmath/secret_settings.py"), b"PASSWORD = 1")

    def test_parts(self):
        for part, name in (
            ("tests", "FMath/tmpdata/problems/sum/test.zip"),
            ("git", "FMath/.git/HEAD"),
            ("libraries", "FMath/.venv/bin/python3"),
        ):
            with self.subTest(part=part):
                files = self.make(part)
                self.assertIn(name, files)
                self.assertNotIn("FMath/.git/HEAD" if part != "git" else "FMath/.venv/bin/python3", files)
                site_copy.get_file("fmath-test").unlink()

    def test_rights_links_and_times_stay(self):
        code = self.top / "FMath"
        (code / "manage.py").chmod(0o750)
        os.utime(code / "manage.py", (MIDNIGHT, MIDNIGHT))
        os.utime(code / "tmpdata/logs/site.log", (0, 0))  # before the first year that a zip file knows
        (code / "link").symlink_to("manage.py")
        (code / "broken").symlink_to("nowhere")
        (code / "folder").symlink_to("tmath")
        (code / "empty").mkdir(mode=0o700)
        (code / "Đề bài.txt").write_text("đề")
        os.mkfifo(code / "pipe")
        with open(os.fsencode(code) + b"/bad\xff.txt", "w"):
            pass
        entries = self.make()
        self.assertEqual(stat.S_IMODE(entries["FMath/manage.py"].external_attr >> 16), 0o750)
        self.assertEqual(entries["FMath/manage.py"].date_time, (2025, 12, 26, 0, 0, 0))
        self.assertEqual(entries["FMath/tmpdata/logs/site.log"].date_time, (1980, 1, 1, 0, 0, 0))
        for name, target in (("link", b"manage.py"), ("broken", b"nowhere"), ("folder", b"tmath")):
            self.assertTrue(stat.S_ISLNK(entries[f"FMath/{name}"].external_attr >> 16))
            self.assertEqual(self.read(f"FMath/{name}"), target)
        self.assertTrue(entries["FMath/empty/"].is_dir())
        self.assertEqual(self.read("FMath/Đề bài.txt").decode(), "đề")
        self.assertIn("FMath/bad\ufffd.txt", entries)
        self.assertNotIn("FMath/pipe", entries)

    def test_only_what_gets_smaller_is_compressed(self):
        (self.top / "FMath/long.txt").write_text("a" * 100_000)
        entries = self.make("tests")
        self.assertEqual(entries["FMath/tmpdata/problems/sum/test.zip"].compress_type, zipfile.ZIP_STORED)
        self.assertLess(entries["FMath/long.txt"].compress_size, 1000)

    def test_files_that_come_and_go(self):
        add_file = site_copy.add_file

        def add_changing_file(archive, path, name, *rest):
            if name.endswith("/manage.py"):
                os.unlink(path)
            if name.endswith("/site.log"):
                Path(path).write_text("log, and more")
            add_file(archive, path, name, *rest)

        with mock.patch.object(site_copy, "add_file", add_changing_file):
            files = self.make()
        self.assertNotIn("FMath/manage.py", files)
        self.assertEqual(self.read("FMath/tmpdata/logs/site.log"), b"log, and more")
        self.assertEqual(self.left_out, [])

    @skipUnless(os.geteuid(), "root may read everything")
    def test_what_the_site_may_not_read(self):
        code = self.top / "FMath"
        (code / "manage.py").chmod(0)
        (code / "tmath").chmod(0)
        self.addCleanup((code / "tmath").chmod, 0o700)
        files = self.make()
        self.assertEqual(self.left_out, [f"{code}/manage.py", f"{code}/tmath"])
        self.assertNotIn("FMath/manage.py", files)
        self.assertIn("FMath/tmpdata/logs/site.log", files)

    def test_progress_and_stopping(self):
        class Stop(Exception):
            pass

        heard = []
        with mock.patch.object(site_copy.time, "monotonic", side_effect=range(1, 1000)):
            self.make("tests", "git", report=lambda *numbers: heard.append(numbers))
            total = heard[0][1]
            self.assertEqual([done for done, _total in heard], sorted(done for done, _total in heard))
            self.assertEqual(heard[-1], (total, total))
            site_copy.get_file("fmath-test").unlink()
            with self.assertRaises(Stop):
                self.make(report=mock.Mock(side_effect=Stop))
        self.assertEqual(os.listdir(self.root), [])

    def test_a_full_disk(self):
        with mock.patch.object(site_copy.shutil, "disk_usage", return_value=SimpleNamespace(free=site_copy.SPARE)):
            with self.assertRaises(site_copy.SiteCopyError):
                self.make()
        self.assertEqual(os.listdir(self.root), [])

    def test_a_file_that_another_one_is_writing(self):
        self.root.mkdir()
        other = self.root / "fmath-test.dang-ghi"
        other.write_text("x")
        with self.assertRaises(FileExistsError):
            self.make()
        self.assertEqual(other.read_text(), "x")

    def test_nobody_else_can_read_the_file(self):
        self.make()
        self.assertEqual(stat.S_IMODE(site_copy.get_file("fmath-test").stat().st_mode) & 0o007, 0)
        self.assertEqual(stat.S_IMODE(self.root.stat().st_mode) & 0o007, 0)

    def test_old_files_go(self):
        site_copy.clean_up()  # without a folder yet
        self.root.mkdir()
        old, new, other = self.root / "fmath-1.zip", self.root / "fmath-2.zip", self.root / "notes.txt"
        for path in (old, new, other):
            path.write_text("x")
        past = timezone.now().timestamp() - site_copy.KEEP_SECONDS - 60
        os.utime(old, (past, past))
        os.utime(other, (past, past))
        site_copy.clean_up()
        self.assertEqual(sorted(os.listdir(self.root)), ["fmath-2.zip", "notes.txt"])
        newest = self.root / "fmath-3.zip"
        newest.write_text("x")
        site_copy.clean_up(newest=newest)
        self.assertEqual(sorted(os.listdir(self.root)), ["fmath-3.zip", "notes.txt"])


@skipUnless(which("mysqldump"), "needs mysqldump")
class DatabaseTestCase(FolderMixin, TransactionTestCase):
    def test_database_and_uploads(self):
        create_user(username="in_the_dump")
        files = self.make("data")
        self.assertIn("uploads/avatars/1.png", files)
        dump = gzip.open(BytesIO(self.read("database.sql.gz"))).read()
        self.assertIn(b"in_the_dump", dump)
        # What fmath-dump --khoi-phuc looks for
        self.assertIn(b"\nCREATE TABLE `judge_problem`", dump)
        self.assertNotIn(b"\nUSE `", dump)
        self.assertTrue(dump.strip().splitlines()[-1].startswith(b"-- Dump completed"))

    def test_a_dump_that_fails(self):
        with mock.patch.object(site_copy, "settings", mock.Mock(wraps=site_copy.settings)) as settings:
            settings.BASE_DIR = self.top / "FMath"
            settings.MEDIA_ROOT = ""
            settings.SITE_COPY_ROOT = self.root
            settings.DEFAULT_USER_TIME_ZONE = "UTC"
            settings.DATABASES = {
                "default": {"HOST": "127.0.0.1", "PORT": "1", "USER": "nobody", "PASSWORD": "Geheim", "NAME": "x"}
            }
            with self.assertRaises(site_copy.SiteCopyError) as caught:
                self.make("data")
        self.assertNotIn("Geheim", str(caught.exception))
        self.assertEqual(os.listdir(self.root), [])


class PagesTestCase(FolderMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = create_owner("copy_owner")
        cls.superuser = create_user(username="copy_superuser", is_superuser=True, is_staff=True)
        cls.staff = create_user(username="copy_staff", is_staff=True)
        cls.member = create_user(username="copy_member")

    def open(self):
        self.client.force_login(self.owner)
        self.assertRedirects(self.client.post(page(), {"_password": PASSWORD}), page())

    def create_copy(self, text="zip", **fields):
        name = f"fmath-{SiteCopy.objects.count()}"
        copy = SiteCopy.objects.create(name=name, user=self.owner, task_id=str(uuid4()), **fields)
        if copy.size is not None:
            self.root.mkdir(exist_ok=True)
            site_copy.get_file(copy.name).write_text(text)
        return copy

    def file_url(self, copy, salt=SALT):
        return page("file", signing.dumps(copy.pk, salt=salt))

    def read_link(self, response, copy):
        """The address of the file on the page. It holds the time, so one made here may differ from it."""
        links = set(re.findall(r'href="([^"]*/file/([^"/]+)/)"', response.content.decode()))
        self.assertEqual([signing.loads(key, salt=SALT) for _url, key in links], [copy.pk])
        return links.pop()[0]

    def test_nobody_but_the_super_admin_gets_in(self):
        copy = self.create_copy(size=3)
        for user, status in ((self.superuser, 403), (self.staff, 403), (self.member, 302), (None, 302)):
            self.client.logout()
            if user:
                self.client.force_login(user)
            for url in (page(), page("make"), page("delete", copy.pk), page("lock"), self.file_url(copy)):
                with self.subTest(user=user and user.username, url=url):
                    self.assertEqual(self.client.get(url).status_code, status)
                    self.assertEqual(self.client.post(url, {"_password": PASSWORD}).status_code, status)
        self.assertTrue(copy.is_there)
        self.assertEqual(SiteCopy.objects.count(), 1)

    def test_only_the_super_admin_sees_it_in_the_menu(self):
        for user, times in ((self.owner, 1), (self.superuser, 0), (self.staff, 0)):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertContains(self.client.get(reverse("admin:index")), f'href="{page()}"', times)

    def test_the_password_comes_first(self):
        copy = self.create_copy(size=3)
        self.client.force_login(self.owner)
        for url in (page(), page("make"), page("delete", copy.pk)):
            with self.subTest(url=url):
                for response in (self.client.get(url), self.client.post(url, {"part": "git"})):
                    self.assertContains(response, 'name="_password"')
                    self.assertNotContains(response, "/file/")
        self.assertTrue(copy.is_there)
        self.assertEqual(SiteCopy.objects.count(), 1)

    def test_scripts_on_other_pages_get_nothing(self):
        copy = self.create_copy(size=3)
        self.open()
        for value in ("empty", "iframe"):
            self.assertEqual(self.client.get(page(), HTTP_SEC_FETCH_DEST=value).status_code, 403)
        response = self.client.get(page(), HTTP_SEC_FETCH_DEST="document")
        # Without this a script could open the page in a new window and read the address of the file there
        self.assertEqual(response["Cross-Origin-Opener-Policy"], "noopener-allow-popups")
        self.assertNotContains(response, f'"{page("file", copy.pk)}"')
        for url in (page("file", copy.pk), self.file_url(copy, salt="another"), self.file_url(copy)[:-2] + "/"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_download(self):
        copy = self.create_copy(size=3)
        self.open()
        url = self.read_link(self.client.get(page()), copy)
        self.client.post(page("lock"))
        # Goes on after the page has been locked, and when the browser takes up a broken download
        response = self.client.get(url, HTTP_SEC_FETCH_DEST="empty")
        self.assertEqual(b"".join(response.streaming_content), b"zip")
        self.assertEqual(response["Content-Disposition"], f'attachment; filename="{copy.name}.zip"')
        self.assertIn("no-store", response["Cache-Control"])
        copy.refresh_from_db()
        self.assertIsNotNone(copy.downloaded_on)

    @override_settings(SITE_COPY_INTERNAL="/copies/")
    def test_nginx_sends_the_file(self):
        copy = self.create_copy(size=3)
        self.client.force_login(self.owner)
        response = self.client.get(self.file_url(copy))
        self.assertEqual(response["X-Accel-Redirect"], f"/copies/{copy.name}.zip")
        self.assertEqual(response["Content-Type"], "application/zip")
        self.assertIn("private", response["Cache-Control"])
        self.assertEqual(response.content, b"")

    def test_the_address_of_a_file_does_not_last(self):
        copy = self.create_copy(size=3)
        self.client.force_login(self.owner)
        url = self.file_url(copy)
        with mock.patch("django.core.signing.time.time", return_value=timezone.now().timestamp() + 25 * 3600):
            self.assertEqual(self.client.get(url).status_code, 404)
        site_copy.get_file(copy.name).unlink()
        self.assertRedirects(self.client.get(url), page())

    def test_packing(self):
        self.open()
        with mock.patch("judge.admin.site_copy.make_site_copy.apply_async") as start:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(page("make"), {"part": ["git", "tests", "nonsense"]})
            copy = SiteCopy.objects.get()
            self.assertEqual(copy.parts, ["tests", "git"])
            self.assertEqual(copy.user, self.owner)
            self.assertIn(reverse("task_status", args=[copy.task_id]), response["Location"])
            start.assert_called_once_with((copy.pk,), task_id=copy.task_id)
            self.assertContains(self.client.get(page()), page("delete", copy.pk))
            # A second click leads to the same file
            with self.captureOnCommitCallbacks(execute=True):
                self.assertEqual(self.client.post(page("make"))["Location"], response["Location"])
            self.assertEqual(start.call_count, 1)
            # One that the server never finished does not block the next
            SiteCopy.objects.update(started_on=timezone.now() - timedelta(hours=2))
            self.assertContains(self.client.get(page()), page("make"))
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(page("make"))
            self.assertEqual(start.call_count, 2)

    def test_the_task(self):
        older = self.create_copy(size=3)
        copy = self.create_copy(parts=["git"])
        with mock.patch.object(make_site_copy, "update_state"):
            make_site_copy(copy.pk)
        copy.refresh_from_db()
        self.assertEqual((copy.problem, copy.size), ("", site_copy.get_file(copy.name).stat().st_size))
        self.assertTrue(copy.is_there)
        self.assertFalse(older.is_there)
        self.open()
        self.read_link(self.client.get(page()), copy)
        self.client.post(page("delete", copy.pk))
        self.assertFalse(copy.is_there)
        self.assertNotContains(self.client.get(page()), "/file/")

    def test_stopping_the_task(self):
        copy = self.create_copy()
        self.open()

        def stop(*args, **kwargs):
            self.assertRedirects(self.client.post(page("delete", copy.pk)), page())

        with mock.patch.object(site_copy.time, "monotonic", side_effect=range(1, 1000)):
            with mock.patch.object(make_site_copy, "update_state", side_effect=stop):
                make_site_copy(copy.pk)
        copy.refresh_from_db()
        self.assertTrue(copy.problem)
        self.assertIsNone(copy.size)
        self.assertEqual(os.listdir(self.root), [])

    def test_a_problem_is_shown(self):
        copy = self.create_copy()
        with mock.patch.object(site_copy, "make", side_effect=OSError("<disk>")), self.assertRaises(OSError):
            make_site_copy(copy.pk)
        self.open()
        self.assertContains(self.client.get(page()), "&lt;disk&gt;")
        with mock.patch.object(site_copy, "make", side_effect=lambda name, *_: ["/etc/closed"]):
            closed = self.create_copy()
            self.root.mkdir(exist_ok=True)
            site_copy.get_file(closed.name).write_text("zip")
            make_site_copy(closed.pk)
        self.assertContains(self.client.get(page()), "/etc/closed")
