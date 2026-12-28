from datetime import datetime, timedelta
from io import BytesIO
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from judge.models import ContestSubmission, Homework, Submission, SubmissionSource
from judge.models.tests.util import (
    create_contest,
    create_contest_participation,
    create_contest_problem,
    create_organization,
    create_problem,
    create_problem_group,
    create_problem_type,
    create_submission,
    create_user,
)
from judge.utils.homework import get_results, get_students


class HomeworkTestCase(TestCase):
    fixtures = ["language_all.json"]

    @classmethod
    def setUpTestData(cls):
        cls.now = timezone.now()
        cls.deadline = cls.now - timedelta(hours=1)
        cls.teacher = create_user(username="teacher")
        cls.school = create_organization(name="class", admins=("teacher",))
        cls.other_school = create_organization(name="other", admins=("teacher",))
        names = {"an": "Tran Van Ánh", "binh": "Le Bình", "chi": "=1+1\x08", "teacher": "Zed"}
        for username, name in names.items():
            profile = create_user(username=username).profile
            profile.name = name
            profile.save()
            profile.organizations.add(cls.school)
            setattr(cls, username, profile.user)
        cls.outsider = create_user(username="outsider")

        easy, hard = create_problem_group("1. easy"), create_problem_group("2. hard")
        cls.topic = create_problem_type("graphs")
        cls.hard = create_problem(code="hard", name="Đoạn con", points=8, group=hard, is_public=True, types=("graphs",))
        cls.easy = create_problem(code="easy", name="Dò mìn", points=2, group=easy, is_public=True)
        cls.secret = create_problem(code="secret", points=1, is_public=False)
        cls.foreign = create_problem(
            code="foreign", points=1, is_public=True, is_organization_private=True, organizations=("other",)
        )
        cls.homework = Homework.objects.create(organization=cls.school, title="Week 1", deadline=cls.deadline)
        cls.homework.problems.set([cls.easy, cls.hard])

    def setUp(self):
        cache.clear()

    def get_url(self, name, *args, organization=None):
        organization = organization or self.school
        return reverse(name, args=[organization.id, organization.slug, *args])

    def get(self, user, name, *args, data=None, **options):
        cache.clear()
        self.client.force_login(user)
        return self.client.get(self.get_url(name, *args, **options), data)

    def submit_all(self):
        """One in time and one too late, half a solution, and a solution from long before it became homework."""
        before, after = self.deadline - timedelta(minutes=1), self.deadline + timedelta(minutes=1)
        create_submission(self.an, self.easy, date=before)
        create_submission(self.an, self.hard, "WA", points=2, date=before)
        create_submission(self.an, self.hard, date=after)
        create_submission(self.binh, self.easy, "WA", points=1.99, date=before)
        create_submission(self.binh, self.easy, "WA", points=1, date=before)
        create_submission(self.binh, self.hard, date=self.now - timedelta(days=300))
        create_submission(self.teacher, self.easy, date=before)

    def test_what_everybody_has_done(self):
        self.submit_all()
        students = get_students(self.school)
        # By the given name, which comes last. Teachers do no homework.
        self.assertEqual([student.user.username for student in students], ["chi", "an", "binh"])
        results = get_results(self.homework, students)
        self.assertEqual(
            {
                (user.username, problem.code): (result.state, result.percent)
                for user in (self.an, self.binh, self.chi)
                for problem in (self.easy, self.hard)
                if (result := results.get((user.profile.id, problem.id)))
            },
            {
                ("an", "easy"): ("solved", 100),
                ("an", "hard"): ("late", 25),
                ("binh", "easy"): ("tried", 99),
                ("binh", "hard"): ("solved", 100),
            },
        )

    def test_the_teacher_sees_the_table(self):
        self.submit_all()
        response = self.get(self.teacher, "homework", self.homework.id)
        self.assertEqual([student.user for student, _ in response.context["rows"]], [self.chi, self.an, self.binh])
        self.assertEqual(response.context["solved_by"], [1, 2])
        self.assertEqual(response.context["finished"], 1)
        self.assertContains(response, reverse("user_submissions", args=["hard", "an"]))
        self.assertContains(response, "cell-late", count=1)
        self.assertContains(response, "99%")

    def test_members_only_see_their_own_results(self):
        self.submit_all()
        response = self.get(self.an, "homework", self.homework.id)
        self.assertEqual([result.state for _, result in response.context["own"]], ["solved", "late"])
        self.assertEqual(response.context["rows"], [])
        self.assertNotContains(response, "Bình")
        self.assertNotContains(response, "homework-table")

    def test_everybody_else_finds_nothing(self):
        details = self.get_url("homework", self.homework.id)
        self.assertRedirects(self.client.get(details), f"{reverse('auth_login')}?next={details}")
        for user, names in (
            (self.outsider, ("homework", "homework_edit", "homework_table", "homework_create", "homework_problems")),
            (self.an, ("homework_edit", "homework_table", "homework_create", "homework_problems")),
        ):
            for name in names:
                with self.subTest(user=user.username, page=name):
                    args = () if name in ("homework_create", "homework_problems") else (self.homework.id,)
                    self.assertEqual(self.get(user, name, *args).status_code, 404)
                    self.assertEqual(self.client.post(self.get_url(name, *args)).status_code, 404)
            self.assertEqual(self.client.post(self.get_url("homework_delete", self.homework.id)).status_code, 404)
        # Not even a teacher gets it under the address of another class
        self.assertEqual(
            self.get(self.teacher, "homework", self.homework.id, organization=self.other_school).status_code, 404
        )
        self.assertTrue(Homework.objects.filter(id=self.homework.id).exists())

    def test_the_excel_file(self):
        self.submit_all()
        response = self.get(self.teacher, "homework_table", self.homework.id)
        sheet = load_workbook(BytesIO(response.content)).active
        rows = list(sheet.iter_rows(min_row=2, values_only=True))
        self.assertEqual(
            rows,
            [
                ("=1+1", "chi", None, None, 0, 0),
                ("Tran Van Ánh", "an", 100, 25, 1, 1),
                ("Le Bình", "binh", 99, 100, 1, 0),
            ],
        )
        # A name is never a formula, and nothing in it breaks the file
        self.assertEqual(sheet["A2"].data_type, "s")

    def fill_in(self, **changes):
        return {
            "title": "Week 2",
            "deadline": timezone.localtime(self.now + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M"),
            "note": "",
            "problems": [self.easy.id],
            **changes,
        }

    def test_giving_homework(self):
        url = self.get_url("homework_create")
        self.assertEqual(self.get(self.teacher, "homework_create").status_code, 200)
        response = self.client.post(url, self.fill_in(problems=[self.hard.id, self.easy.id]))
        homework = Homework.objects.get(title="Week 2")
        self.assertRedirects(response, homework.get_absolute_url())
        self.assertEqual((homework.organization, homework.author), (self.school, self.teacher.profile))
        self.assertEqual(set(homework.problems.all()), {self.easy, self.hard})
        self.assertFalse(homework.is_over)

    def test_what_cannot_be_homework(self):
        self.client.force_login(self.teacher)
        many = [create_problem(code=f"many{number}", is_public=True).id for number in range(51)]
        for changes, field in (
            ({"deadline": "2020-01-01T10:00"}, "deadline"),
            ({"deadline": "tomorrow"}, "deadline"),
            ({"problems": []}, "problems"),
            # Members could not open them
            ({"problems": [self.secret.id]}, "problems"),
            ({"problems": [self.easy.id, self.foreign.id]}, "problems"),
            ({"problems": ["x"]}, "problems"),
            ({"problems": many}, "problems"),
            ({"title": ""}, "title"),
        ):
            with self.subTest(changes=field):
                response = self.client.post(self.get_url("homework_create"), self.fill_in(**changes))
                self.assertEqual(list(response.context["form"].errors), [field])
        self.assertEqual(Homework.objects.count(), 1)

    def test_changing_homework_that_is_over(self):
        self.client.force_login(self.teacher)
        # The form speaks of the time where the teacher is
        deadline = datetime(2026, 1, 1, 23, 59, tzinfo=ZoneInfo(self.teacher.profile.timezone))
        over = Homework.objects.create(organization=self.school, title="Old", deadline=deadline)
        over.problems.add(self.easy)
        url = self.get_url("homework_edit", over.id)
        self.assertContains(self.client.get(url), 'value="2026-01-01T23:59"')
        # Its deadline may stay as it is, but cannot be moved to another day that is over
        self.client.post(url, self.fill_in(title="New name", deadline="2026-01-01T23:59", problems=[self.hard.id]))
        over.refresh_from_db()
        self.assertEqual((over.title, list(over.problems.all())), ("New name", [self.hard]))
        response = self.client.post(url, self.fill_in(deadline="2026-01-02T23:59"))
        self.assertEqual(list(response.context["form"].errors), ["deadline"])

    def test_deleting_homework(self):
        self.submit_all()
        count = Submission.objects.count()
        url = self.get_url("homework_delete", self.homework.id)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertRedirects(self.client.post(url), self.school.get_absolute_url())
        self.assertFalse(Homework.objects.exists())
        self.assertEqual(Submission.objects.count(), count)

    def find(self, **query):
        response = self.get(self.teacher, "homework_problems", data=query)
        return [problem["code"] for problem in response.json()["problems"]]

    def test_finding_problems(self):
        self.assertEqual(self.find(), ["easy", "hard"])
        self.assertEqual(self.find(term="Đoạn"), ["hard"])
        # Many type without diacritics
        self.assertEqual(self.find(term="con doan"), ["hard"])
        self.assertEqual(self.find(term="EASY"), ["easy"])
        self.assertEqual(self.find(term="secret"), [])
        self.assertEqual(self.find(topic=self.topic.id), ["hard"])
        self.assertEqual(self.find(level=self.easy.group_id), ["easy"])
        self.assertEqual(self.find(level=self.easy.group_id, term="doan"), [])
        self.assertEqual(self.find(level="x"), ["easy", "hard"])

    def test_where_members_see_it(self):
        self.homework.deadline = self.now + timedelta(days=2)
        self.homework.save()
        link = f'href="{self.homework.get_absolute_url()}"'
        for user, on_home_page, on_class_page in ((self.an, 1, 1), (self.teacher, 0, 1), (self.outsider, 0, 0)):
            with self.subTest(user.username):
                self.assertContains(self.get(user, "organization_home"), link, count=on_class_page)
                self.assertContains(self.client.get(reverse("home")), link, count=on_home_page)
        self.client.logout()
        cache.clear()
        self.assertNotContains(self.client.get(self.school.get_absolute_url()), link)


class ReadingSubmissionsTestCase(TestCase):
    """The teachers of a class can open what their students submit."""

    fixtures = ["language_all.json"]

    @classmethod
    def setUpTestData(cls):
        for username in ("teacher", "colleague", "stranger", "student", "classmate"):
            setattr(cls, username, create_user(username=username))
        cls.school = create_organization(name="class", admins=("teacher", "colleague"))
        create_organization(name="other", admins=("stranger",))
        for user in (cls.colleague, cls.student, cls.classmate):
            user.profile.organizations.add(cls.school)
        cls.problem = create_problem(code="easy", is_public=True)

    def submit(self, user, **fields):
        submission = create_submission(user, self.problem, "WA", **fields)
        SubmissionSource.objects.create(submission=submission, source="int dap_an;")
        return submission

    def can_open(self, user, submission):
        """Tries the result, the source and the list, which have to agree."""
        cache.clear()
        self.client.force_login(user)
        pages = [
            self.client.get(reverse(name, args=[submission.id])) for name in ("submission_status", "submission_source")
        ]
        self.assertEqual(pages[0].status_code, pages[1].status_code)
        can_open = pages[0].status_code == 200
        if can_open:
            self.assertContains(pages[1], "dap_an")
        row = self.client.get(reverse("submission_single_query"), {"id": submission.id})
        if row.status_code == 200:
            self.assertEqual(f'href="{submission.get_absolute_url()}"' in row.content.decode(), can_open)
        return can_open

    def test_only_the_teachers_of_the_class(self):
        submission = self.submit(self.student)
        for user, expected in (
            (self.student, True),
            (self.teacher, True),
            (self.colleague, True),
            (self.classmate, False),
            (self.stranger, False),
        ):
            with self.subTest(user.username):
                self.assertEqual(self.can_open(user, submission), expected)

    def test_not_what_other_teachers_submit(self):
        self.assertFalse(self.can_open(self.teacher, self.submit(self.colleague)))

    def test_not_what_a_superuser_submits(self):
        # A teacher could have taken them off the admins of the class before
        owner = create_user(username="owner", is_superuser=True)
        owner.profile.organizations.add(self.school)
        self.assertFalse(self.can_open(self.teacher, self.submit(owner)))

    def test_not_for_a_hidden_problem(self):
        submission = self.submit(self.student)
        self.problem.is_public = False
        self.problem.save()
        self.assertFalse(self.can_open(self.teacher, submission))
        self.assertTrue(self.can_open(self.student, submission))

    def test_not_after_somebody_left_the_class(self):
        submission = self.submit(self.student)
        self.student.profile.organizations.remove(self.school)
        self.assertFalse(self.can_open(self.teacher, submission))

    def test_a_contest_has_to_be_over(self):
        hour = timedelta(hours=1)
        now = timezone.now()
        contest = create_contest(key="final", is_visible=True, start_time=now - hour, end_time=now + hour)
        submission = self.submit(self.student, contest_object=contest)
        ContestSubmission.objects.create(
            submission=submission,
            problem=create_contest_problem(contest=contest, problem=self.problem),
            participation=create_contest_participation(contest=contest, user="student"),
        )
        self.assertFalse(self.can_open(self.teacher, submission))
        contest.end_time = now - timedelta(minutes=1)
        contest.save()
        self.assertTrue(self.can_open(self.teacher, submission))
        # Many problems of contests stay hidden, but whoever took part has seen them
        self.problem.is_public = False
        self.problem.save()
        self.assertTrue(self.can_open(self.teacher, submission))

    def test_the_table_also_leads_to_old_submissions(self):
        submission = self.submit(self.student, date=timezone.now() - timedelta(days=200))
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("user_submissions", args=["easy", "student"]))
        self.assertContains(response, f'href="{submission.get_absolute_url()}"')
        # The list of everybody only has the last 30 days
        response = self.client.get(reverse("all_submissions"))
        self.assertNotContains(response, f'href="{submission.get_absolute_url()}"')

    def test_members_are_told(self):
        for user, expected in ((self.student, 1), (self.stranger, 1), (self.teacher, 0)):
            with self.subTest(user.username):
                cache.clear()
                self.client.force_login(user)
                response = self.client.get(self.school.get_absolute_url())
                self.assertContains(response, "can read what its members submit", count=expected)
