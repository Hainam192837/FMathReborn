from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from judge.models import Homework
from judge.models.tests.util import (
    create_contest,
    create_contest_problem,
    create_organization,
    create_problem,
    create_solution,
    create_submission,
    create_user,
)

GUIDE = """Count the pairs first.

??? "Sample code"
    ```cpp
    int secret_answer = 42;
    ```
"""


@override_settings(TMATH_SAMPLE_CODE_TRIES=3)
class SampleCodeTestCase(TestCase):
    fixtures = ["language_all.json"]

    @classmethod
    def setUpTestData(cls):
        cls.now = timezone.now()
        cls.student = create_user(username="student")
        cls.teacher = create_user(username="teacher")
        cls.setter = create_user(username="setter", user_permissions=("edit_own_problem",))
        cls.problem = create_problem(code="pairs", is_public=True, points=5, authors=("setter",))
        create_solution(problem=cls.problem, is_public=True, publish_on=cls.now - timedelta(days=1), content=GUIDE)
        cls.school = create_organization(name="class", admins=("teacher",))
        cls.student.profile.organizations.add(cls.school)

    def read(self, user=None):
        # Pages are kept for some seconds, and which problems somebody has solved from one test to the next
        cache.clear()
        if user is not None:
            self.client.force_login(user)
        response = self.client.get(reverse("problem_editorial", args=[self.problem.code]))
        # Everybody may read how it works
        self.assertContains(response, "Count the pairs first.")
        return response

    def assertOpen(self, response):
        self.assertContains(response, "secret_answer")
        self.assertIsNone(response.context["code_lock"])
        self.assertNotContains(response, 'class="code-lock"')

    def assertClosed(self, response):
        # Not only hidden: whoever looks into the source of the page finds nothing either
        self.assertNotContains(response, "secret_answer")
        self.assertNotContains(response, "Sample code</summary>")
        self.assertContains(response, 'class="code-lock"', count=1)
        return response.context["code_lock"]

    def test_visitors_have_to_log_in(self):
        self.assertTrue(self.assertClosed(self.read()).needs_login)

    def test_it_opens_after_enough_wrong_submissions(self):
        self.assertEqual(self.assertClosed(self.read(self.student)).tries, 0)
        create_submission(self.student, self.problem, "WA")
        create_submission(self.student, self.problem, "TLE")
        # These say nothing about how hard somebody has tried
        create_submission(self.student, self.problem, "CE", status="CE")
        create_submission(self.student, self.problem, None, status="IE")
        create_submission(self.student, self.problem, None, status="QU")
        create_submission(self.teacher, self.problem, "WA")
        self.assertEqual(self.assertClosed(self.read(self.student)).tries, 2)
        create_submission(self.student, self.problem, "RTE")
        self.assertOpen(self.read(self.student))

    def test_it_opens_for_those_who_solved_it(self):
        create_submission(self.student, self.problem)
        self.assertOpen(self.read(self.student))

    def test_teachers_and_setters_always_see_it(self):
        for user in (
            self.teacher,
            self.setter,
            create_user(username="reader", user_permissions=("see_private_solution",)),
            create_user(username="boss", is_superuser=True),
        ):
            with self.subTest(user.username):
                self.assertOpen(self.read(user))

    def test_in_a_contest_only_a_solution_opens_it(self):
        contest = create_contest(
            key="final",
            is_visible=True,
            start_time=self.now - timedelta(hours=1),
            end_time=self.now + timedelta(hours=1),
        )
        create_contest_problem(contest=contest, problem=self.problem)
        for _ in range(3):
            create_submission(self.student, self.problem, "WA")
        self.assertTrue(self.assertClosed(self.read(self.student)).in_contest)
        create_submission(self.student, self.problem)
        self.assertOpen(self.read(self.student))

    def test_an_old_contest_closes_nothing(self):
        contest = create_contest(
            key="old", is_visible=True, start_time=self.now - timedelta(hours=3), end_time=self.now - timedelta(hours=1)
        )
        create_contest_problem(contest=contest, problem=self.problem)
        for _ in range(3):
            create_submission(self.student, self.problem, "WA")
        self.assertOpen(self.read(self.student))

    def test_as_homework_only_a_solution_opens_it(self):
        homework = Homework.objects.create(
            organization=self.school, title="Week 1", deadline=self.now + timedelta(days=1)
        )
        homework.problems.add(self.problem)
        for _ in range(3):
            create_submission(self.student, self.problem, "WA")
        self.assertEqual(self.assertClosed(self.read(self.student)).homework, homework)
        # For others it is a problem as any other
        outsider = create_user(username="outsider")
        for _ in range(3):
            create_submission(outsider, self.problem, "WA")
        self.assertOpen(self.read(outsider))

        homework.deadline = self.now - timedelta(minutes=1)
        homework.save()
        self.assertOpen(self.read(self.student))

    def test_a_guide_without_code_needs_no_lock(self):
        problem = create_problem(code="words", is_public=True)
        create_solution(problem=problem, is_public=True, publish_on=self.now - timedelta(days=1), content="Only words.")
        response = self.client.get(reverse("problem_editorial", args=[problem.code]))
        self.assertContains(response, "Only words.")
        self.assertNotContains(response, 'class="code-lock"')
