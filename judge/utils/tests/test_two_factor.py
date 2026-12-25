import json
from io import StringIO
from unittest.mock import patch

import pyotp
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from reversion.models import Version

from judge.models import LoggedInUser, Profile
from judge.models.tests.util import create_user
from judge.utils.two_factor import TRIES, WrongCode, use_code

PASSWORD = "the-Passw0rd-of-2fa"
KEY = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
API_LOGINS = ("/api/v3/auth/login", "/api/app/v2/auth/login/", "/api/app/auth/login/")


@override_settings(SESSION_COOKIE_DOMAIN=None, DMOJ_API_JWT_SECRET_KEY="unit-tests-only-" * 4)
class TwoFactorTestCase(TestCase):
    fixtures = ["language_all.json"]

    def setUp(self):
        self.user = create_user(username="tf_owner", is_superuser=True, is_staff=True)
        self.user.set_password(PASSWORD)
        self.user.save()
        self.profile = self.user.profile
        cache.delete(f"two-factor:tries:{self.profile.pk}")

    def turn_on(self):
        self.profile.turn_on_two_factor(KEY)
        return self.profile.generate_scratch_codes()

    def code(self):
        return pyotp.TOTP(KEY).now()

    def wrong_code(self):
        totp = pyotp.TOTP(KEY)
        current = totp.timecode(timezone.now())
        good = {totp.generate_otp(current + n) for n in range(-3, 5)}
        return next(code for code in ("000000", "111111", "222222") if code not in good)

    def log_in(self, client=None, page="auth_login"):
        client = client or self.client
        return client.post(reverse(page), {"username": self.user.username, "password": PASSWORD, "next": "/user"})

    def send_code(self, code, page="login_2fa", client=None, query=""):
        return (client or self.client).post(reverse(page) + query, {"totp_or_scratch_code": code})

    def is_in(self, client=None):
        return (client or self.client).get(reverse("user_edit_profile")).status_code == 200

    # ---------- On the site ----------

    def test_without_it_the_password_is_enough(self):
        self.log_in()
        self.assertTrue(self.is_in())
        self.assertRedirects(self.client.get(reverse("login_2fa")), reverse("user_page"), fetch_redirect_response=False)

    def test_an_old_mark_of_a_security_key_locks_nobody_out(self):
        Profile.objects.filter(pk=self.profile.pk).update(is_webauthn_enabled=True)
        self.log_in()
        self.assertTrue(self.is_in())

    def test_the_password_alone_opens_no_page(self):
        self.turn_on()
        for page in ("auth_login", "admin:login"):
            client = self.client_class()
            self.log_in(client, page)
            names = ("password_change", "disable_2fa", "scratch_codes", "enable_2fa")
            for url in ("/", "/user", "/admin/", "/api/v2/users", "/api/verify-admin/", *map(reverse, names)):
                with self.subTest(page=page, url=url):
                    response = client.get(url)
                    self.assertEqual(response.status_code, 302)
                    self.assertEqual(response["Location"].split("?")[0], reverse("login_2fa"))
            self.assertEqual(client.post(reverse("edit_profile", args=[self.profile.pk]), {}).status_code, 302)

    def test_code_opens_the_page_that_was_wanted(self):
        self.turn_on()
        self.log_in()
        self.assertContains(self.client.get(reverse("login_2fa")), "totp_or_scratch_code")
        response = self.send_code(self.code(), query="?next=/problems/")
        self.assertRedirects(response, "/problems/", fetch_redirect_response=False)
        self.assertTrue(self.is_in())
        self.client.get(reverse("auth_logout"))
        self.log_in()
        self.assertFalse(self.is_in())

    def test_next_does_not_lead_to_another_site(self):
        self.turn_on()
        self.log_in()
        response = self.send_code(self.code(), query="?next=https://example.com/")
        self.assertRedirects(response, reverse("user_page"), fetch_redirect_response=False)

    def test_wrong_codes(self):
        self.turn_on()
        self.log_in()
        for code in ("", "abc", self.wrong_code(), "A" * 16, "é" * 6, "1" * 60):
            with self.subTest(code):
                self.assertEqual(self.send_code(code).status_code, 200)
                self.assertFalse(self.is_in())
            cache.delete(f"two-factor:tries:{self.profile.pk}")

    def test_code_works_once(self):
        self.turn_on()
        code = self.code()
        use_code(self.profile, f" {code[:3]} {code[3:]} ")
        with self.assertRaises(WrongCode):
            use_code(Profile.objects.get(pk=self.profile.pk), code)

    def test_backup_code_works_once(self):
        codes = self.turn_on()
        self.log_in()
        self.send_code(codes[0].lower())
        self.assertTrue(self.is_in())
        self.assertEqual(json.loads(Profile.objects.get(pk=self.profile.pk).scratch_codes), codes[1:])
        with self.assertRaises(WrongCode):
            use_code(self.profile, codes[0])

    def test_guessing_is_stopped(self):
        self.turn_on()
        wrong = self.wrong_code()
        for _ in range(TRIES):
            with self.assertRaises(WrongCode):
                use_code(self.profile, wrong)
        with self.assertRaises(WrongCode):
            use_code(self.profile, self.code())
        with patch("judge.utils.two_factor.TRIES", TRIES + 10):
            use_code(self.profile, self.code())

    def test_the_password_alone_does_not_end_the_session_of_the_owner(self):
        self.turn_on()
        self.log_in()
        self.send_code(self.code())
        thief = self.client_class()
        self.log_in(thief)
        thief.get(reverse("login_2fa"))
        self.assertTrue(self.is_in())
        self.assertEqual(LoggedInUser.objects.get(user=self.user).session_key, self.client.session.session_key)

    # ---------- Turning it on and off ----------

    def test_turning_on(self):
        self.log_in()
        self.assertContains(self.client.get(reverse("user_edit_profile")), reverse("enable_2fa"))
        page = self.client.get(reverse("enable_2fa"))
        self.assertIn("no-store", page["Cache-Control"])
        key = page.context["totp_key"] if page.context else self.client.session["totp_enable_key"]
        self.assertContains(page, key)
        codes = json.loads(Profile.objects.get(pk=self.profile.pk).scratch_codes)
        for code in codes:
            self.assertContains(page, code)

        wrong = "000000" if pyotp.TOTP(key).now() != "000000" else "000001"
        self.assertContains(self.send_code(wrong, "enable_2fa"), key)
        self.assertFalse(Profile.objects.get(pk=self.profile.pk).is_totp_enabled)

        response = self.send_code(pyotp.TOTP(key).now(), "enable_2fa")
        self.assertRedirects(response, reverse("user_edit_profile"), fetch_redirect_response=False)
        profile = Profile.objects.get(pk=self.profile.pk)
        self.assertTrue(profile.is_totp_enabled)
        self.assertEqual(profile.totp_key, key)
        self.assertNotIn("totp_enable_key", self.client.session)
        # This session goes on, and the page now offers the other things
        self.assertContains(self.client.get(reverse("user_edit_profile")), reverse("disable_2fa"))
        self.assertEqual(self.client.get(reverse("enable_2fa")).status_code, 302)

    def test_posting_before_the_key_was_shown(self):
        self.log_in()
        self.assertRedirects(self.send_code("123456", "enable_2fa"), reverse("enable_2fa"))

    def test_turning_off_and_new_backup_codes_need_a_code(self):
        old = self.turn_on()
        self.log_in()
        self.send_code(old[0])
        for page in ("scratch_codes", "disable_2fa"):
            self.assertEqual(self.client.get(reverse(page)).status_code, 200)
            self.assertEqual(self.send_code(self.wrong_code(), page).status_code, 200)
        profile = Profile.objects.get(pk=self.profile.pk)
        self.assertTrue(profile.is_totp_enabled)
        self.assertEqual(json.loads(profile.scratch_codes), old[1:])

        page = self.send_code(old[1], "scratch_codes")
        new = json.loads(Profile.objects.get(pk=self.profile.pk).scratch_codes)
        self.assertFalse(set(new) & set(old))
        for code in new:
            self.assertContains(page, code)

        self.send_code(new[0], "disable_2fa")
        profile = Profile.objects.get(pk=self.profile.pk)
        self.assertEqual((profile.is_totp_enabled, profile.totp_key, profile.scratch_codes), (False, None, None))

    def test_command_for_a_lost_phone(self):
        self.turn_on()
        call_command("disable_2fa", self.user.username, stdout=StringIO())
        self.log_in()
        self.assertTrue(self.is_in())
        for name in (self.user.username, "tf_nobody"):
            with self.assertRaises(CommandError):
                call_command("disable_2fa", name)

    def test_admins_turn_it_off_for_members_but_not_for_the_super_admin(self):
        self.turn_on()
        Profile.objects.filter(pk=self.profile.pk).update(super_admin=True)
        member = create_user(username="tf_member").profile
        member.turn_on_two_factor(KEY)
        self.client.force_login(create_user(username="tf_admin", is_superuser=True, is_staff=True))
        action = {"action": "turn_off_two_factor", "_selected_action": [member.pk, self.profile.pk]}
        self.client.post(reverse("admin:judge_profile_changelist"), action)
        self.assertFalse(Profile.objects.get(pk=member.pk).is_totp_enabled)
        self.assertTrue(Profile.objects.get(pk=self.profile.pk).is_totp_enabled)
        self.assertEqual(self.client.get(reverse("admin:judge_profile_change", args=[member.pk])).status_code, 200)

    # ---------- Programs ----------

    def ask_api(self, url, **more):
        data = {"username": self.user.username, "password": PASSWORD, **more}
        return self.client.post(url, json.dumps(data), content_type="application/json")

    def test_programs_need_the_code_too(self):
        for url in API_LOGINS:
            self.assertEqual(self.ask_api(url).status_code, 200, url)
        codes = self.turn_on()
        for url, code in zip(API_LOGINS, codes):
            with self.subTest(url):
                response = self.ask_api(url)
                self.assertEqual(response.status_code, 403)
                self.assertNotIn("access_token", response.json())
                self.assertEqual(self.ask_api(url, code=self.wrong_code()).status_code, 403)
                self.assertIn("access_token", self.ask_api(url, code=code).json())
                self.assertEqual(self.ask_api(url, code=code).status_code, 403)
                self.assertEqual(self.ask_api(url, password="wrong", code=code).status_code, 401)
            cache.delete(f"two-factor:tries:{self.profile.pk}")
        self.assertEqual(self.ask_api(API_LOGINS[0]).json()["code"], "two_factor_required")
        self.assertEqual(self.ask_api(API_LOGINS[0], code="1").json()["code"], "two_factor_wrong")

    # ---------- What is stored ----------

    def test_the_database_holds_no_readable_key(self):
        codes = self.turn_on()
        with connection.cursor() as cursor:
            cursor.execute("SELECT totp_key, scratch_codes FROM judge_profile WHERE id = %s", [self.profile.pk])
            stored = "".join(cursor.fetchone())
        for secret in (KEY, *codes):
            self.assertNotIn(secret, stored)
        self.log_in()
        self.send_code(codes[0])
        self.client.post(reverse("user_edit_avatar"), {})
        self.client.post(reverse("remove_api_token"))
        versions = Version.objects.get_for_object(self.profile)
        self.assertTrue(versions)
        for version in versions:
            self.assertNotIn(KEY, version.serialized_data)
            self.assertNotIn("scratch_codes", version.serialized_data)

    def test_after_a_new_secret_key_nobody_gets_in_but_pages_work(self):
        self.turn_on()
        with override_settings(SECRET_KEY="another key"), self.assertLogs("judge.encrypted", "ERROR"):
            profile = Profile.objects.get(pk=self.profile.pk)
            self.assertIsNone(profile.totp_key)
            with self.assertRaises(WrongCode):
                use_code(profile, self.code())
