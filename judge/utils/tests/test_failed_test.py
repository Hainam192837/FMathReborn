import shutil
import tempfile
import zipfile
from datetime import timedelta
from pathlib import Path
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from judge.models import ProblemData, ProblemTestCase, SubmissionTestCase
from judge.models.problem_data import problem_data_storage
from judge.models.tests.util import (
    create_contest,
    create_contest_participation,
    create_contest_problem,
    create_problem,
    create_submission,
    create_user,
)
from judge.utils.failed_test import find_difference


class FindDifferenceTestCase(SimpleTestCase):
    def check(self, output, answer, wrong, wanted, output_is_cut=False):
        difference = find_difference(output, answer, output_is_cut)
        words = [text[slice(*place)] if place else None for text, place in zip((output, answer), difference)]
        self.assertEqual(words, [wrong, wanted])

    def test_the_first_word_that_differs(self):
        self.check("1 2 3\n4 5 6\n", "1 2 3\n4 7 6\n", "5", "7")
        self.check("12", "1", "12", "1")

    def test_spaces_and_blank_lines_do_not_count(self):
        self.check("\n 1   2\n\n3", "1 2\n3\n", None, None)

    def test_something_is_missing_or_too_much(self):
        self.check("1 2", "1 2 3", None, "3")
        self.check("1 2 3", "1 2", "3", None)
        self.check("1\n", "1\n2 3\n", None, "2 3")
        self.check("1\n2 3\n", "1\n", "2 3", None)

    def test_the_end_of_a_cut_output_is_no_mistake(self):
        self.check("10 20 3", "10 20 30\n40", None, None, output_is_cut=True)
        self.check("10\n20\n", "10\n20\n30\n", None, None, output_is_cut=True)
        self.check("10 20 4", "10 20 30\n40", "4", "30", output_is_cut=True)
        self.check("10 21 3", "10 20 30\n40", "21", "20", output_is_cut=True)


@override_settings(TMATH_TESTCASE_VISIBLE_LENGTH=20)
class FailedTestTestCase(TestCase):
    fixtures = ["language_all.json"]
    TESTS = [("1 1", "2"), ("7 " * 30, "210"), ("20 <3>", "input3 & answer3"), ("4 4", "8")]

    @classmethod
    def setUpTestData(cls):
        cls.user = create_user(username="student")
        cls.problem = create_problem(code="aplusb", is_public=True, points=5)

    def setUp(self):
        cache.clear()
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        patcher = mock.patch.dict(problem_data_storage.__dict__, {"location": folder, "base_location": folder})
        patcher.start()
        self.addCleanup(patcher.stop)

        (Path(folder) / "aplusb").mkdir()
        self.archive = Path(folder) / "aplusb" / "tests.zip"
        with zipfile.ZipFile(self.archive, "w") as archive:
            for number, (input, answer) in enumerate(self.TESTS, 1):
                archive.writestr(f"{number}.in", input)
                archive.writestr(f"{number}.out", answer)
                ProblemTestCase.objects.create(
                    dataset=self.problem,
                    order=number,
                    type="C",
                    input_file=f"{number}.in",
                    output_file=f"{number}.out",
                    points=1,
                    is_pretest=False,
                )
        ProblemData.objects.create(problem=self.problem, zipfile="aplusb/tests.zip")
        self.client.force_login(self.user)

    def submit(self, failed, result="WA", **fields):
        """failed: {number of the test: what the program printed}"""
        submission = create_submission(self.user, self.problem, result, **fields)
        for number in range(1, len(self.TESTS) + 1):
            SubmissionTestCase.objects.create(
                submission=submission,
                case=number,
                status=result if number in failed else "AC",
                output=failed.get(number, ""),
                points=number not in failed,
                total=1,
                time=0.1,
                memory=1000,
            )
        return submission

    def open(self, submission):
        response = self.client.get(reverse("submission_status", args=[submission.id]))
        self.assertEqual(response.status_code, 200)
        return response

    def test_input_answer_and_output_stand_side_by_side(self):
        response = self.open(self.submit({4: "8 9", 1: "2 5"}))
        test = response.context["failed_test"]
        self.assertEqual((test.number, test.is_first), (1, True))
        self.assertEqual((test.input, test.answer, test.output), ("1 1", "2", "2 5"))
        self.assertContains(response, "2 <mark>5</mark>", html=False)

    def test_long_tests_are_left_out(self):
        response = self.open(self.submit({2: "1", 3: "<b>"}))
        test = response.context["failed_test"]
        self.assertEqual((test.number, test.is_first), (3, False))
        # Whatever stands in a test or comes out of a program is only text
        self.assertContains(response, "20 &lt;3&gt;")
        self.assertNotContains(response, "<b>")

        response = self.open(self.submit({2: "1"}))
        self.assertIsNone(response.context["failed_test"])
        self.assertNotContains(response, "7 7 7")

    def test_only_a_wrong_answer_has_a_mistake_to_be_marked(self):
        test = self.open(self.submit({1: "3"}, "TLE")).context["failed_test"]
        self.assertEqual((test.number, test.wrong, test.wanted), (1, None, None))

    def test_a_solution_shows_no_test(self):
        self.assertIsNone(self.open(self.submit({}, "AC")).context["failed_test"])

    def test_not_while_the_problem_is_in_a_contest(self):
        now = timezone.now()
        submission = self.submit({1: "3"})
        contest = create_contest(
            key="final", is_visible=True, start_time=now - timedelta(hours=1), end_time=now + timedelta(hours=1)
        )
        create_contest_problem(contest=contest, problem=self.problem)
        self.assertNotContains(self.open(submission), 'id="failed-test"')

        contest.end_time = now - timedelta(minutes=1)
        contest.save()
        self.assertContains(self.open(submission), 'id="failed-test"')

        # Somebody who does the old contest again is in a contest too
        self.user.profile.current_contest = create_contest_participation(contest=contest, user="student", virtual=1)
        self.user.profile.save()
        response = self.client.get(reverse("submission_status", args=[submission.id]))
        self.assertNotContains(response, 'id="failed-test"', status_code=response.status_code)

    def test_a_problem_may_keep_its_tests_to_itself(self):
        self.problem.testcase_visibility_mode = "O"
        self.problem.save()
        response = self.open(self.submit({1: "3"}))
        self.assertIsNone(response.context["failed_test"])
        self.assertNotContains(response, 'id="failed-test"')

    def test_a_lost_file_breaks_nothing(self):
        submission = self.submit({1: "3"})
        self.archive.write_bytes(b"not a zip file")
        self.assertIsNone(self.open(submission).context["failed_test"])
        self.archive.unlink()
        self.assertIsNone(self.open(submission).context["failed_test"])

    def test_with_pretests_the_numbers_are_not_certain(self):
        self.problem.cases.filter(order=3).update(is_pretest=True)
        self.assertIsNone(self.open(self.submit({1: "3"})).context["failed_test"])
