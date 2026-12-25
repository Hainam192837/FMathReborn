from importlib import import_module

from django.apps import apps
from django.test import TestCase
from django.urls import reverse

from judge.models import Language, Submission
from judge.models.tests.util import create_problem, create_user


class SubmitPageTestCase(TestCase):
    fixtures = ["language_all.json"]

    @classmethod
    def setUpTestData(cls):
        cls.user = create_user(username="submit_user")
        cls.problem = create_problem(code="aplusb", is_public=True, allowed_languages=("CPP14", "PY3"))
        cls.other = create_problem(code="python", is_public=True, allowed_languages=("PY3",))

    def test_a_file_can_be_chosen(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("problem_submit", args=[self.problem.code]))
        self.assertContains(response, '<input id="source_file" type="file"', count=1)

    def test_themis_is_offered_wherever_cpp14_is(self):
        Language.objects.filter(key="CPPTHEMIS").delete()
        migration = import_module("judge.migrations.0208_avatar_and_themis")
        for _ in range(2):
            migration.add_themis(apps, None)
        themis = Language.objects.get(key="CPPTHEMIS")
        self.assertEqual((themis.name, themis.extension), ("C++ Themis", "cpp"))
        self.assertEqual(list(themis.problem_set.all()), [self.problem])

    def test_the_migration_leaves_a_new_site_alone(self):
        Language.objects.filter(key__in=("CPPTHEMIS", "CPP14")).delete()
        import_module("judge.migrations.0208_avatar_and_themis").add_themis(apps, None)
        self.assertFalse(Language.objects.filter(key="CPPTHEMIS").exists())
        self.assertFalse(Submission.objects.exists())
