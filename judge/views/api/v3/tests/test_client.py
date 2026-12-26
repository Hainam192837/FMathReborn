import json
from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from judge.middleware import RateLimitMiddleware
from judge.models import (
    ContestParticipation,
    ContestSubmission,
    Judge,
    Language,
    ProblemData,
    Rating,
    Submission,
    SubmissionSource,
    SubmissionTestCase,
)
from judge.models.tests.util import (
    CommonDataMixin,
    create_contest,
    create_contest_participation,
    create_contest_problem,
    create_problem,
    create_user,
)
from judge.views.api.v3.services.statements import read_statement
from judge.views.api.v3.token import _create_token

STATEMENT = """Tính tổng $a + b$, xem [hình](/martor/hinh.png).

## Ví dụ 1

**Dữ liệu vào**

```
1 2
```

**Kết quả**

```
3
```
"""


class StatementTestCase(SimpleTestCase):
    def samples(self, page):
        return [(sample["input"], sample["output"]) for sample in read_statement(page, "https://fmath.test/")[1]]

    def test_code_blocks_with_labels(self):
        page = (
            "<h2>Dữ liệu vào</h2><p>Hai số.</p><h2>Dữ liệu ra</h2><p>Tổng.</p>"
            "<h2>Sample Input 1</h2><pre><code>1 2\n</code></pre><h2>Sample Output 1</h2><pre>3</pre>"
            "<p><strong>Input:</strong></p><pre>4 5</pre><p>Output</p><pre>9</pre><p>Giải thích</p><pre>4 + 5</pre>"
        )
        self.assertEqual(self.samples(page), [("1 2\n", "3\n"), ("4 5\n", "9\n")])

    def test_table(self):
        page = (
            "<table><thead><tr><th>Input</th><th>Output</th><th>Giải thích</th></tr></thead>"
            "<tbody><tr><td>3<br>1 2 3</td><td>6</td><td>1 + 2 + 3</td></tr></tbody></table>"
        )
        self.assertEqual(self.samples(page), [("3\n1 2 3\n", "6\n")])

    def test_nothing_to_find(self):
        self.assertEqual(self.samples("<p>Đề bài</p><pre>một đoạn mã</pre>"), [])
        self.assertEqual(read_statement("", "https://fmath.test/"), ("", []))

    def test_links_become_absolute(self):
        page = '<p>Xem <a href="/problem/a">bài A</a> <img src="/martor/h.png"></p>'
        page, _ = read_statement(page, "https://fmath.test/")
        self.assertIn('href="https://fmath.test/problem/a"', page)
        self.assertIn('src="https://fmath.test/martor/h.png"', page)


class ClientTestCase(CommonDataMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        now = timezone.now()
        cls.student = create_user(username="hocsinh")
        cls.other = create_user(username="bancunglop")
        cls.problem = create_problem(
            code="tong",
            name="Đoạn con lớn nhất",
            description=STATEMENT,
            points=10,
            is_public=True,
            allowed_languages=("CPP17", "PY3"),
        )
        cls.secret = create_problem(
            code="bimat", name="Đề bí mật", description="Chưa ai được xem", allowed_languages=("CPP17", "PY3")
        )
        judge = Judge.objects.create(name="may-cham", online=True)
        judge.problems.set([cls.problem, cls.secret])
        judge.runtimes.set(Language.objects.filter(key__in=("CPP17", "PY3", "PAS")))

        cls.running = create_contest(key="dangthi", is_visible=True, name="Đang thi")
        cls.running_problem = create_contest_problem(contest=cls.running, problem=cls.secret, order=0)
        cls.coming = create_contest(
            key="sapthi", is_visible=True, start_time=now + timedelta(days=1), end_time=now + timedelta(days=2)
        )
        create_contest_problem(contest=cls.coming, problem=cls.secret, order=0)

    def setUp(self):
        cache.clear()
        # The judges are not running here
        patcher = patch("judge.models.submission.judge_submission")
        self.judge = patcher.start()
        self.addCleanup(patcher.stop)

    def ask(self, path, user=None, data=None, api="/api/v3"):
        token = _create_token(user or self.student, 60, "access")
        headers = {"Authorization": f"Bearer {token}"}
        if data is None:
            return self.client.get(api + path, headers=headers)
        return self.client.post(api + path, json.dumps(data), content_type="application/json", headers=headers)

    def submit(self, path, source="int main() {}", language="CPP17", user=None):
        return self.ask(f"/client/{path}/submit", user, {"language": language, "source": source})

    def assertProblem(self, response, status, code):
        self.assertEqual((response.status_code, response.json().get("code")), (status, code), response.content)

    def enter(self, contest, user=None, **kwargs):
        profile = (user or self.student).profile
        profile.current_contest = create_contest_participation(contest=contest, user=profile, **kwargs)
        profile.save()
        return profile.current_contest

    # Start and problems

    def test_info_is_open_and_the_rest_needs_a_token(self):
        self.assertIn("latest", self.client.get("/api/v3/client/info").json()["versions"])
        self.assertEqual(self.client.get("/api/v3/client/start").status_code, 401)

    def test_start(self):
        data = self.ask("/client/start").json()
        self.assertEqual(data["user"]["username"], "hocsinh")
        self.assertIsNone(data["user"]["contest"])
        self.assertEqual({row["key"] for row in data["languages"]}, {"CPP17", "PY3", "PAS"})

    def test_problem_list(self):
        def codes(query):
            return [row["code"] for row in self.ask("/client/problems" + query).json()["items"]]

        self.assertEqual(codes(""), ["tong"])
        self.assertEqual(codes("?search=doan+con"), ["tong"])
        self.assertEqual(codes("?search=đoạn+LỚN"), ["tong"])
        self.assertEqual(codes("?search=bi+mat"), [])
        self.assertEqual(codes("?state=solved"), [])
        self.assertEqual(codes("?state=new"), ["tong"])
        Submission.objects.create(
            user=self.student.profile,
            problem=self.problem,
            language=Language.objects.get(key="PY3"),
            status="D",
            result="AC",
            points=10,
            case_points=1,
            case_total=1,
        )
        cache.clear()
        self.assertEqual(codes("?state=solved"), ["tong"])
        self.assertEqual(codes("?state=new"), [])
        self.assertEqual(self.ask("/client/problems?page=99").json()["page"], 1)

    def test_problem(self):
        data = self.ask("/client/problems/tong").json()
        self.assertEqual(data["samples"], [{"input": "1 2\n", "output": "3\n"}])
        self.assertIn('href="http://testserver/martor/hinh.png"', data["statement"])
        self.assertEqual({row["key"] for row in data["languages"]}, {"CPP17", "PY3"})
        self.assertProblem(self.ask("/client/problems/bimat"), 404, "no_problem")
        self.assertProblem(self.ask("/client/problems/khongco"), 404, "no_problem")

    # Submitting

    def test_submit(self):
        response = self.submit("problems/tong", "print(1)", "PY3")
        self.assertEqual(response.status_code, 200, response.content)
        submission = Submission.objects.get(id=response.json()["id"])
        self.assertEqual((submission.source.source, submission.language.key), ("print(1)", "PY3"))
        self.assertIsNone(submission.contest_object)
        self.judge.assert_called_once()

    @override_settings(MAX_LEN_SOURCE=20)
    def test_submit_checks(self):
        self.assertProblem(self.submit("problems/tong", language="PAS"), 400, "language")
        self.assertProblem(self.submit("problems/tong", language="XYZ"), 400, "language")
        self.assertProblem(self.submit("problems/tong", " \n"), 400, "empty_source")
        self.assertProblem(self.submit("problems/tong", "x" * 21), 400, "source_too_long")
        self.assertProblem(self.submit("problems/bimat"), 404, "no_problem")
        self.problem.banned_users.add(self.student.profile)
        self.assertProblem(self.submit("problems/tong"), 403, "banned")
        self.judge.assert_not_called()
        self.assertFalse(Submission.objects.exists())

    @override_settings(DMOJ_SUBMISSION_LIMIT=2)
    def test_submit_waits_for_the_queue(self):
        self.assertEqual([self.submit("problems/tong").status_code for _ in range(3)], [200, 200, 429])

    def test_statement_that_can_only_be_read(self):
        self.problem.is_public = False
        self.problem.public_description = True
        self.problem.save()
        self.assertFalse(self.ask("/client/problems/tong").json()["can_submit"])
        self.assertProblem(self.submit("problems/tong"), 403, "read_only")

    # Submissions

    def make_submission(self, user=None, **kwargs):
        submission = Submission.objects.create(
            user=(user or self.student).profile,
            problem=self.problem,
            language=Language.objects.get(key="CPP17"),
            **kwargs,
        )
        SubmissionSource.objects.create(submission=submission, source="mã nguồn")
        return submission

    def test_submission_detail(self):
        submission = self.make_submission(status="D", result="WA", points=5, case_points=1, case_total=2)
        SubmissionTestCase.objects.create(submission=submission, case=1, status="AC", output="kín", points=1, total=1)
        SubmissionTestCase.objects.create(submission=submission, case=2, status="WA", output="sai", points=0, total=1)
        data = self.ask(f"/client/submissions/{submission.id}").json()
        self.assertEqual(
            (data["source"], data["graded"], data["points"], data["max_points"]), ("mã nguồn", True, 5, 10)
        )
        tests = [(test["number"], test["result"], test["output"]) for test in data["tests"]]
        self.assertEqual(tests, [(1, "AC", ""), (2, "WA", "sai")])
        self.assertNotIn("source", self.ask(f"/client/submissions/{submission.id}?source=false").json())
        self.assertProblem(self.ask(f"/client/submissions/{submission.id}", self.other), 404, "no_submission")

    def test_messages_of_the_compiler_and_of_the_judge(self):
        broken = self.make_submission(status="CE", result="CE", error="\x1b[01m\x1b[Kloi.cpp:1\x1b[m\x1b[K thiếu ;")
        failed = self.make_submission(status="IE", result="IE", error="Traceback: /home/judge")
        self.assertEqual(self.ask(f"/client/submissions/{broken.id}").json()["message"], "loi.cpp:1 thiếu ;")
        self.assertEqual(self.ask(f"/client/submissions/{failed.id}").json()["message"], "")

    def test_only_own_submissions_are_listed(self):
        mine = self.make_submission(status="D", result="AC", points=10)
        self.make_submission(self.other, status="D", result="AC", points=10)
        self.assertEqual([row["id"] for row in self.ask("/client/submissions").json()["items"]], [mine.id])
        self.assertEqual(self.ask("/client/submissions?problem=khac").json()["count"], 0)

    # Contests

    def test_problems_stay_hidden_until_the_person_is_in_the_contest(self):
        for key in ("sapthi", "dangthi"):
            self.assertIsNone(self.ask(f"/client/contests/{key}").json()["problems"])
            self.assertProblem(self.ask(f"/client/contests/{key}/problems/0"), 403, "join_first")
            for api, path in (
                ("/api/v3", f"/contests/{key}/problems"),
                ("/api/v3", f"/contests/{key}/problems/bimat"),
            ):
                self.assertProblem(self.ask(path, api=api), 403, "join_first")
        self.enter(self.running)
        names = [row["name"] for row in self.ask("/client/contests/dangthi").json()["problems"]]
        self.assertEqual(names, [self.running_problem.temporary_name])
        data = self.ask("/client/contests/dangthi/problems/0").json()
        self.assertIn("Chưa ai được xem", data["statement"])
        # The real name could lead to the solution
        self.assertNotIn("Đề bí mật", json.dumps(data, ensure_ascii=False))
        self.assertEqual(self.ask("/contests/dangthi/problems/bimat").status_code, 200)

    def test_older_programs_cannot_read_the_problems_either(self):
        self.enter(self.running)
        for name in ("api_app", "api_app_v2"):
            with self.subTest(name):
                self.assertFalse(self.coming.can_read_problems(self.student))
                self.assertTrue(self.running.can_read_problems(self.student))
        self.assertTrue(self.coming.can_read_problems(self.users["superuser"]))
        self.assertFalse(self.running.can_read_problems(self.other))

    def test_join_and_leave(self):
        self.running.access_code = "mo-ra"
        self.running.save()
        self.assertTrue(self.ask("/client/contests/dangthi").json()["needs_code"])
        self.assertProblem(self.ask("/client/contests/dangthi/join", data={}), 403, "access_code")
        self.assertProblem(self.ask("/client/contests/dangthi/join", data={"access_code": "sai"}), 403, "access_code")
        self.assertProblem(self.ask("/client/contests/sapthi/join", data={}), 400, "not_open")
        response = self.ask("/client/contests/dangthi/join", data={"access_code": "mo-ra"})
        self.assertEqual(response.json()["participation"]["key"], "dangthi")
        self.assertEqual(self.ask("/client/start").json()["user"]["contest"]["key"], "dangthi")
        self.assertProblem(
            self.ask("/client/contests/dangthi/join", data={"access_code": "mo-ra"}), 400, "in_other_contest"
        )
        self.running.forbidden_leave = True
        self.running.save()
        self.assertProblem(self.ask("/client/contests/dangthi/leave", data={}), 403, "forbidden_leave")
        self.running.forbidden_leave = False
        self.running.save()
        self.assertEqual(self.ask("/client/contests/dangthi/leave", data={}).status_code, 200)
        self.assertProblem(self.ask("/client/contests/dangthi/leave", data={}), 400, "not_in_contest")

    def test_submit_in_a_contest(self):
        self.assertProblem(self.submit("contests/dangthi/problems/0"), 403, "join_first")
        participation = self.enter(self.running)
        first = self.submit("contests/dangthi/problems/0").json()["id"]
        second = self.submit("contests/dangthi/problems/0").json()["id"]
        self.assertNotEqual(first, second)
        self.assertEqual(participation.submissions.count(), 2)
        self.assertEqual(Submission.objects.get(id=first).contest_object, self.running)

    def test_contest_rules(self):
        self.enter(self.running)
        self.running.forbidden_words = "goto  vector"
        self.running.fastio = True
        self.running.save()
        response = self.submit("contests/dangthi/problems/0", "int main() { goto x; }")
        self.assertProblem(response, 400, "fastio")
        response = self.submit("contests/dangthi/problems/0", "ios::sync_with_stdio(false); goto x;")
        self.assertProblem(response, 400, "forbidden_word")
        self.assertEqual(response.json()["word"], "goto")
        self.running.is_limit_language = True
        self.running.limit_language = Language.objects.get(key="PY3")
        self.running.save()
        self.assertProblem(self.submit("contests/dangthi/problems/0"), 400, "language")
        languages = self.ask("/client/contests/dangthi/problems/0").json()["languages"]
        self.assertEqual([row["key"] for row in languages], ["PY3"])

    def test_problem_with_many_answers(self):
        self.assertTrue(self.ask("/client/problems/tong").json()["one_answer"])
        ProblemData.objects.update_or_create(problem=self.problem, defaults={"checker": "floats"})
        self.assertFalse(self.ask("/client/problems/tong").json()["one_answer"])

    @override_settings(DMOJ_SUBMISSION_LIMIT=9)
    def test_number_of_submissions(self):
        self.enter(self.running)
        self.running_problem.max_submissions = 2
        self.running_problem.save()
        answers = [self.submit("contests/dangthi/problems/0") for _ in range(3)]
        self.assertEqual([answer.json().get("submissions_left") for answer in answers], [1, 0, None])
        self.assertProblem(answers[2], 403, "no_submissions_left")

        # On the website a limit of 0 is no limit
        self.running_problem.max_submissions = 0
        self.running_problem.save()
        answer = self.submit("contests/dangthi/problems/0")
        self.assertEqual((answer.status_code, answer.json()["submissions_left"]), (200, None))

    def test_locked_problem(self):
        self.enter(self.running)
        create_contest_problem(contest=self.running, problem=self.problem, order=1, limit_problem=1)
        self.assertProblem(self.ask("/client/contests/dangthi/problems/1"), 403, "locked")
        self.assertProblem(self.submit("contests/dangthi/problems/1"), 403, "locked")

    def test_other_problems_are_closed_during_a_contest(self):
        self.enter(self.running)
        response = self.ask("/client/problems/tong")
        self.assertProblem(response, 403, "in_contest")
        self.assertEqual(response.json()["contest"], "dangthi")
        self.assertProblem(self.submit("problems/tong"), 403, "in_contest")
        self.assertEqual(self.ask("/client/problems").status_code, 200)
        self.ask("/client/contests/dangthi/leave", data={})
        self.assertEqual(self.ask("/client/problems/tong").status_code, 200)

    def test_exam_keeps_only_the_last_solution(self):
        self.running.is_exam_contest = True
        self.running.delay_contest = True
        self.running.save()
        participation = self.enter(self.running)
        first = self.submit("contests/dangthi/problems/0", "một").json()["id"]
        second = self.submit("contests/dangthi/problems/0", "hai", "PY3").json()["id"]
        self.assertEqual(first, second)
        submission = participation.submissions.get().submission
        self.assertEqual((submission.source.source, submission.language.key), ("hai", "PY3"))
        self.assertTrue(self.ask(f"/client/submissions/{first}").json()["delayed"])
        self.judge.assert_not_called()

    def test_time_is_up(self):
        self.running.time_limit = timedelta(hours=1)
        self.running.save()
        self.enter(self.running, real_start=timezone.now() - timedelta(hours=2))
        self.assertProblem(self.submit("contests/dangthi/problems/0"), 403, "join_first")
        response = self.ask("/contests/dangthi/problems/bimat/submit", data={"language_key": "CPP17", "source": "x"})
        self.assertProblem(response, 403, "not_in_contest")
        self.assertFalse(Submission.objects.exists())

    def test_hidden_scoreboard_shows_only_the_own_row(self):
        self.running.scoreboard_visibility = self.running.SCOREBOARD_AFTER_CONTEST
        self.running.save()
        self.enter(self.running)
        self.enter(self.running, self.other)
        for path in ("/client/contests/dangthi/ranking", "/contests/dangthi/leaderboard"):
            data = self.ask(path).json()
            rows = data["rows"] if isinstance(data, dict) else data
            self.assertEqual([(row["username"], row["rank"]) for row in rows], [("hocsinh", "???")])
        self.running.scoreboard_visibility = self.running.SCOREBOARD_VISIBLE
        self.running.save()
        self.assertEqual(len(self.ask("/client/contests/dangthi/ranking").json()["rows"]), 2)

    def test_ranking_cells(self):
        self.running.format_name = "tmath"
        self.running.save()
        create_contest_problem(contest=self.running, problem=self.problem, order=1)
        for user, minutes, attempts in ((self.student, 40, (("WA", 0), ("AC", 100))), (self.other, 20, (("AC", 100),))):
            user.profile.name = f"Bạn {user.username}"
            user.profile.rating = 1250
            user.profile.save()
            participation = self.enter(self.running, user, real_start=timezone.now() - timedelta(hours=1))
            for index, (result, points) in enumerate(attempts):
                submission = self.make_submission(user, status="D", result=result, points=points)
                date = participation.start + timedelta(minutes=minutes + index)
                Submission.objects.filter(id=submission.id).update(date=date, contest_object=self.running)
                ContestSubmission.objects.create(
                    submission=submission, problem=self.running_problem, participation=participation, points=points
                )
            participation.recompute_results()

        data = self.ask("/client/contests/dangthi/ranking").json()
        self.assertEqual(
            [(row["label"], row["name"]) for row in data["problems"]], [("A", "Problem A"), ("B", "Problem B")]
        )
        rows = {row["username"]: row for row in data["rows"]}
        self.assertEqual((rows["hocsinh"]["name"], rows["hocsinh"]["rating"]), ("Bạn hocsinh", 1250))
        solved, untouched = rows["hocsinh"]["problem_cells"]
        self.assertEqual((solved["status"], solved["penalty"], solved["first"]), ("full-score", "1", False))
        self.assertEqual(untouched, {"has_data": False, "first": False})
        solved = rows["bancunglop"]["problem_cells"][0]
        self.assertEqual((solved["points"], solved["penalty"], solved["first"]), ("100", None, True))

        # Alone on a hidden scoreboard, being first would tell something about the others
        self.running.scoreboard_visibility = self.running.SCOREBOARD_AFTER_CONTEST
        self.running.save()
        rows = self.ask("/client/contests/dangthi/ranking", self.other).json()["rows"]
        self.assertEqual([row["problem_cells"][0]["first"] for row in rows], [False])

    def test_contest_list(self):
        self.running.is_exam_contest = True
        self.running.save()
        create_contest(key="daxong", is_visible=True, end_time=timezone.now() - timedelta(days=1))
        create_contest(key="an", is_visible=False)
        ContestParticipation.objects.create(contest=self.running, user=self.student.profile)
        data = self.ask("/client/contests").json()
        present = [(row["key"], row["joined"]) for row in data["present"]]
        self.assertEqual(present, [("dangthi", True), ("sapthi", False)])
        self.assertEqual([row["key"] for row in data["past"]["items"]], ["daxong"])
        self.assertProblem(self.ask("/client/contests/an"), 404, "no_contest")

    def test_contest_search(self):
        yesterday = timezone.now() - timedelta(days=1)
        for key, name in (("qn", "HSG9 Quảng Nam 2023"), ("qb", "HSG9 Quảng Bình 2023")):
            topic = "Học sinh giỏi lớp 9, năm học 2022-2023"
            create_contest(key=key, name=name, topic=topic, is_visible=True, end_time=yesterday)
        data = self.ask("/client/contests?search=quang+nam").json()
        self.assertEqual((data["present"], [row["key"] for row in data["past"]["items"]]), ([], ["qn"]))
        self.assertEqual(self.ask("/client/contests?search=lớp+9").json()["past"]["count"], 2)

    # People and tokens

    def test_own_profile(self):
        profile = self.student.profile
        profile.about = "Thích **quy hoạch động**<script>alert(1)</script>"
        profile.save()
        for key, days, rating in (("cu", 9, 1100), ("moi", 3, 1240)):
            contest = create_contest(key=key, is_visible=True, end_time=timezone.now() - timedelta(days=days))
            participation = create_contest_participation(contest=contest, user=profile)
            Rating.objects.create(
                user=profile,
                contest=contest,
                participation=participation,
                rank=2,
                rating=rating,
                volatility=100,
                last_rated=timezone.now(),
            )
        data = self.ask("/client/me").json()
        self.assertEqual((data["username"], data["contest_count"]), ("hocsinh", 2))
        self.assertEqual(
            [(row["key"], row["rating"], row["rank"]) for row in data["ratings"]], [("cu", 1100, 2), ("moi", 1240, 2)]
        )
        self.assertIn("<strong>quy hoạch động</strong>", data["about"])
        self.assertNotIn("<script", data["about"])
        self.assertTrue(data["avatar"].startswith("https://www.gravatar.com/avatar/"))
        self.assertNotIn("email", data)
        self.assertEqual(self.ask("/client/me", self.other).json()["ratings"], [])

    def test_own_picture_has_a_full_address(self):
        # The client is not on this site, so it can do nothing with "/avatars/..."
        profile = self.student.profile
        profile.avatar = "anh.webp"
        profile.save()
        address = self.ask("/client/me").json()["avatar"]
        self.assertRegex(address, r"^https?://[^/]+/avatars/anh\.webp$")

    def test_people(self):
        self.other.profile.performance_points = 50
        self.other.profile.save()
        data = self.ask("/client/people").json()
        self.assertEqual((data["items"][0]["username"], data["items"][0]["place"]), ("bancunglop", 1))
        self.assertEqual([row["place"] for row in self.ask("/client/people?search=hocsinh").json()["items"]], [2])

    def test_new_password_ends_the_sessions(self):
        token = _create_token(self.student, 60, "access")
        headers = {"Authorization": f"Bearer {token}"}
        self.assertEqual(self.client.get("/api/v3/client/start", headers=headers).status_code, 200)
        self.student.set_password("mat-khau-moi")
        self.student.save()
        self.assertEqual(self.client.get("/api/v3/client/start", headers=headers).status_code, 401)

    def test_answers_are_never_given_to_somebody_else(self):
        for path in ("/client/start", "/me", "/contests/dangthi/leaderboard"):
            for person in (self.student, self.other):
                with self.subTest(path, person=person.username):
                    response = self.ask(path, person)
                    self.assertIn("Authorization", response["Vary"])
                    self.assertIn("private", response["Cache-Control"])
        names = [self.ask("/client/start", person).json()["user"]["username"] for person in (self.student, self.other)]
        self.assertEqual(names, ["hocsinh", "bancunglop"])

    def test_requests_are_counted_per_person(self):
        with patch("judge.middleware.get_redis_connection"):
            middleware = RateLimitMiddleware(lambda request: None)
        token = _create_token(self.student, 60, "access")

        def counted_as(path, token):
            request = RequestFactory().get(path, headers={"Authorization": f"Bearer {token}"})
            return middleware._resolve_scope_and_limit(request)[:2]

        self.assertEqual(counted_as("/api/v3/client/start", token), ("user", str(self.student.id)))
        self.assertEqual(counted_as("/api/v3/client/start", token[:-3] + "abc"), ("ip", "127.0.0.1"))
        self.assertEqual(counted_as("/problems/", token), ("ip", "127.0.0.1"))
