from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from judge.models import Language, Profile
from judge.models.tests.util import create_user

PASSWORD = "a-new-Passw0rd-for-you"


class SuperAdminAccountTestCase(TestCase):
    """Nobody may get at the account of the super admin, by whatever page."""

    fixtures = ["language_all.json"]

    @classmethod
    def setUpTestData(cls):
        cls.owner = create_user(username="sa_owner", is_superuser=True, is_staff=True)
        cls.owner.set_password("the-old-Passw0rd")
        cls.owner.save()
        Profile.objects.filter(user=cls.owner).update(super_admin=True)
        cls.superuser = create_user(username="sa_superuser", is_superuser=True, is_staff=True)
        cls.member = create_user(username="sa_member")
        cls.other = create_user(username="sa_other")

    def set_password(self, user):
        url = reverse("admin:auth_user_password_change", args=[user.pk])
        return self.client.post(url, {"password1": PASSWORD, "password2": PASSWORD}).status_code

    def edit(self, user, **changes):
        profile = user.profile
        data = {
            "name": "Somebody",
            "about": "",
            "timezone": profile.timezone,
            "language": Language.get_python3().pk,
            "ace_theme": profile.ace_theme,
            "user_script": "",
            **changes,
        }
        return self.client.post(reverse("edit_profile", args=[profile.pk]), data)

    def script(self, user):
        return Profile.objects.get(user=user).user_script

    def test_superusers_cannot_change_the_account(self):
        self.client.force_login(self.superuser)
        old = User.objects.get(pk=self.owner.pk)
        self.assertEqual(self.set_password(self.owner), 403)
        page = reverse("admin:auth_user_change", args=[self.owner.pk])
        response = self.client.get(page)
        self.assertNotContains(response, 'name="email"')
        self.assertNotContains(response, old.password)
        self.assertEqual(self.client.post(page, {"email": "x@example.com"}).status_code, 403)
        self.assertEqual(self.client.post(reverse("admin:auth_user_delete", args=[old.pk])).status_code, 403)
        action = {"action": "delete_selected", "_selected_action": old.pk, "post": "yes"}
        self.client.post(reverse("admin:auth_user_changelist"), action)
        profile = reverse("admin:judge_profile_change", args=[self.owner.profile.pk])
        self.assertEqual(self.client.post(profile, {"name": "x"}).status_code, 403)
        delete = reverse("admin:judge_profile_delete", args=[self.owner.profile.pk])
        self.assertEqual(self.client.post(delete, {"post": "yes"}).status_code, 403)
        new = User.objects.get(pk=self.owner.pk)
        self.assertEqual((new.password, new.email), (old.password, old.email))
        self.assertTrue(new.profile.super_admin)

    def test_the_rest_still_works(self):
        self.client.force_login(self.superuser)
        self.assertEqual(self.set_password(self.member), 302)
        self.assertTrue(User.objects.get(pk=self.member.pk).check_password(PASSWORD))
        self.assertEqual(self.set_password(self.superuser), 302)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(reverse("admin:auth_user_change", args=[self.owner.pk])), 'name="email"')
        self.assertEqual(self.set_password(self.owner), 302)

    def test_posting_the_profile_form_asks_for_permission_too(self):
        # The script runs on every page that the owner of the profile opens.
        for user, target, status in (
            (self.member, self.other, 404),
            (self.member, self.owner, 404),
            (self.superuser, self.owner, 404),
            (self.superuser, self.other, 302),
            (self.member, self.member, 302),
            (self.owner, self.superuser, 302),
        ):
            with self.subTest(user=user.username, target=target.username):
                self.client.force_login(user)
                before = self.script(target)
                script = "/* %s */" % user.username
                self.assertEqual(self.edit(target, user_script=script).status_code, status)
                self.assertEqual(self.script(target), script if status == 302 else before)
        self.client.logout()
        self.assertEqual(self.edit(self.other, user_script="x").status_code, 302)
        self.assertNotEqual(self.script(self.other), "x")

    def test_accounts_from_a_csv_file_do_not_replace_the_super_admin(self):
        self.client.force_login(self.superuser)
        session = self.client.session
        session["create_csv_user"] = {"data": [], "organization": None}
        session.save()
        url = reverse("create_user_confirm")
        for username, status in (("sa_owner", 200), ("SA_Owner", 200), ("sa_member", 302)):
            with self.subTest(username=username):
                form = {"form-TOTAL_FORMS": 1, "form-INITIAL_FORMS": 1, "form-0-mshv": "1", "form-0-fullname": "X"}
                response = self.client.post(url, {**form, "form-0-username": username})
                self.assertEqual(response.status_code, status)
                if status == 200:
                    self.assertContains(response, "field-error")
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())
        self.assertFalse(User.objects.filter(pk=self.member.pk).exists())

    def test_only_the_name_of_the_super_admin_is_a_rainbow(self):
        self.assertIn("super-admin", Profile.objects.get(user=self.owner).css_class.split())
        for user in (self.superuser, self.member):
            self.assertNotIn("super-admin", Profile.objects.get(user=user).css_class)
        for page, times in ((reverse("user_list"), 1), (reverse("user_page", args=[self.owner.username]), 1)):
            self.assertContains(self.client.get(page), " super-admin", msg_prefix=page)
