"""Each test here plays an attacker who once got through."""

import json
from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

from asgiref.sync import async_to_sync
from asgiref.testing import ApplicationCommunicator
from channels.layers import get_channel_layer
from channels.routing import URLRouter
from django.contrib import admin
from django.contrib.auth import authenticate
from django.contrib.auth.models import Permission, User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape
from openpyxl import load_workbook

from judge.jinja2.markdown import markdown
from judge.middleware import get_client_ip
from judge.models import (
    Comment,
    Contest,
    ContestSubmission,
    Judge,
    Language,
    OrganizationRequest,
    PublicSolution,
    SampleContest,
    Submission,
    SubmissionSource,
)
from judge.models.tests.util import (
    create_contest,
    create_contest_participation,
    create_contest_problem,
    create_organization,
    create_problem,
    create_user,
)
from judge.utils.script_json import script_json
from judge.views.api import api_app, api_app_v2
from judge.views.api.v3 import token as api_v3_token

PASSWORD = "the-Passw0rd-of-tests"
STATEMENT = "Đề thi còn trong phòng kín"
SOURCE = "print(sum(map(int, input().split())))"

ATTACKS = (
    "[bấm](javascript:alert(1))",
    "[bấm](JaVaScRiPt:alert(1))",
    "[bấm](data:text/html,<script>alert(1)</script>)",
    "[a]\n\n[a]: javascript:alert(1)",
    "xin chào\n{: onclick=alert(1) }",
    "![x](x){: onerror=alert(1) }",
    '<iframe src="javascript:alert(1)"></iframe>',
    "<img src=x onerror=alert(1)>",
    "<script>alert(1)</script>",
    "<svg onload=alert(1)></svg>",
    '??? note "<img src=x onerror=alert(1)>"\n    x',
)
# What a browser would run. Escaped text may still contain the same words.
RUNS = r"(?i)<[^>]*\son\w+\s*=|<[^>]*\b(href|src)\s*=\s*[\"']?\s*(javascript|data):|<script|<svg"


class MarkdownAttackTestCase(SimpleTestCase):
    def test_nothing_a_member_writes_runs_in_the_browser_of_others(self):
        for style in ("comment", "default", "self-description", "ticket", "organization-about", "public-solution"):
            for attack in ATTACKS:
                with self.subTest(style=style, attack=attack):
                    self.assertNotRegex(str(markdown(attack, style)), RUNS)
                    self.assertNotRegex(str(markdown(escape(attack), style)), RUNS)

    def test_an_unknown_style_is_not_an_open_door(self):
        self.assertNotRegex(str(markdown("<script>alert(1)</script>", "no-such-style")), RUNS)

    def test_a_member_cannot_lay_a_link_over_the_page(self):
        for text in ("[x](https://example.com){: .fixed .inset-0 .z-50 }", "chữ\n{: #content style='position:fixed' }"):
            page = str(markdown(text, "comment"))
            self.assertNotRegex(page, "class=|id=|position")

    def test_what_members_need_still_works(self):
        text = "**đậm** [bài](/problem/a)\n\n![hình](/martor/h.png)\n\n$a^2$\n\n```python\nprint(1)\n```\n\n- một"
        page = str(markdown(text, "comment"))
        for part in ("<strong>đậm</strong>", 'href="/problem/a"', 'src="/martor/h.png"', "arithmatex", "<li>một</li>"):
            self.assertIn(part, page)
        self.assertIn('class="highlight"', page)
        self.assertIn('class="nb"', page)
        self.assertIn('class="unveil"', str(markdown(text, "comment", lazy_load=True)))
        self.assertIn('class="footnote-ref"', str(markdown("một[^1]\n\n[^1]: hai", "comment")))

    def test_names_cannot_close_the_script(self):
        text = script_json({"name": "</script><script>alert(1)</script>", "and": "<!--&"})
        self.assertNotIn("<", text)
        self.assertEqual(json.loads(text), {"name": "</script><script>alert(1)</script>", "and": "<!--&"})


class WebSocketAttackTestCase(SimpleTestCase):
    def test_a_viewer_cannot_send_results_to_the_others(self):
        from tmath.asgi import ws_patterns

        async def connect(router):
            # Not WebsocketCommunicator of channels, which needs daphne to be installed
            scope = {"type": "websocket", "path": "/ws/submission/khoa/", "headers": [], "subprotocols": []}
            visitor = ApplicationCommunicator(router, scope)
            await visitor.send_input({"type": "websocket.connect"})
            self.assertEqual((await visitor.receive_output())["type"], "websocket.accept")
            return visitor

        async def attack():
            router = URLRouter(ws_patterns)
            attacker, viewer = await connect(router), await connect(router)
            for text in (json.dumps({"type": "grading.end", "message": {"result": "AC"}}), "không phải JSON"):
                await attacker.send_input({"type": "websocket.receive", "text": text})
            forged = not await viewer.receive_nothing(0.3)
            await get_channel_layer().group_send("async_sub_khoa", {"type": "processing"})
            real = json.loads((await viewer.receive_output())["text"])
            for visitor in (attacker, viewer):
                await visitor.send_input({"type": "websocket.disconnect", "code": 1000})
                await visitor.wait()
            return forged, real

        layer = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
        with override_settings(CHANNEL_LAYERS=layer):
            self.assertEqual(async_to_sync(attack)(), (False, {"type": "processing"}))


@override_settings(SESSION_COOKIE_DOMAIN=None, DMOJ_API_JWT_SECRET_KEY="unit-tests-only-" * 4)
class AttackTestCase(TestCase):
    fixtures = ["language_all.json"]

    @classmethod
    def setUpTestData(cls):
        now = timezone.now()
        cls.attacker = create_user(username="ke_tan_cong")
        cls.victim = create_user(username="nan_nhan")
        cls.staff = create_user(username="nhan_vien", is_staff=True)
        cls.boss = create_user(username="sep", is_staff=True, is_superuser=True)
        cls.secret = create_problem(
            code="kin", name="Bài kín", description=STATEMENT, allowed_languages=("PY3", "CPP17")
        )
        cls.python = Language.objects.get(key="PY3")
        judge = Judge.objects.create(name="may-cham", online=True)
        judge.problems.set([cls.secret])
        judge.runtimes.set(Language.objects.filter(key__in=("PY3", "CPP17")))
        cls.coming = create_contest(
            key="sapthi", is_visible=True, start_time=now + timedelta(days=1), end_time=now + timedelta(days=2)
        )
        cls.running = create_contest(
            key="dangthi", is_visible=True, scoreboard_visibility=Contest.SCOREBOARD_AFTER_CONTEST
        )
        cls.past = create_contest(
            key="daxong", is_visible=True, start_time=now - timedelta(days=2), end_time=now - timedelta(days=1)
        )
        for contest in (cls.coming, cls.running, cls.past):
            create_contest_problem(contest=contest, problem=cls.secret, order=1)

    def setUp(self):
        cache.clear()

    def enter(self, user, client=None):
        """Log in, as the site keeps one session for each person."""
        client = client or self.client_class()
        client.force_login(user)
        return client

    def submission_of(self, user, contest=None, **values):
        submission = Submission.objects.create(
            user=user.profile,
            problem=self.secret,
            language=self.python,
            contest_object=contest,
            **{"status": "D", "result": "WA", **values},
        )
        SubmissionSource.objects.create(submission=submission, source=SOURCE)
        if contest is not None:
            participation = create_contest_participation(contest=contest, user=user.profile)
            ContestSubmission.objects.create(
                submission=submission, problem=contest.contest_problems.get(), participation=participation
            )
        return submission

    def join(self, user, contest):
        profile = user.profile
        profile.current_contest = create_contest_participation(contest=contest, user=profile)
        profile.save()
        return profile.current_contest


class ReadingSecretsTestCase(AttackTestCase):
    def test_nobody_reads_the_problems_before_the_contest(self):
        pages = [
            reverse("contest_problem_list", args=("sapthi",)),
            reverse("contest_problem_detail", args=("sapthi", 1)),
            reverse("contest_raw", args=("sapthi",)),
        ]
        for client in (self.client, self.enter(self.attacker)):
            for page in pages:
                with self.subTest(page=page, logged_in=client is not self.client):
                    response = client.get(page, follow=True)
                    self.assertNotContains(response, STATEMENT, status_code=response.status_code)
                    self.assertNotContains(response, "Bài kín", status_code=response.status_code)

    def test_nobody_reads_the_problems_of_a_running_contest_without_joining(self):
        client = self.enter(self.attacker)
        for page in (reverse("contest_problem_detail", args=("dangthi", 1)), reverse("contest_raw", args=("dangthi",))):
            response = client.get(page, follow=True)
            self.assertNotContains(response, STATEMENT, status_code=response.status_code)

        self.join(self.attacker, self.running)
        client = self.enter(self.attacker)
        for name, args in (("contest_problem_detail", ("dangthi", 1)), ("contest_raw", ("dangthi",))):
            self.assertContains(client.get(reverse(name, args=args)), STATEMENT)
        self.assertEqual(client.get(reverse("contest_problem_list", args=("dangthi",))).status_code, 200)

        # A problem that opens only after another one is solved
        self.running.contest_problems.update(limit_problem=1)
        cache.clear()
        for name, args in (("contest_problem_detail", ("dangthi", 1)), ("contest_raw", ("dangthi",))):
            response = client.get(reverse(name, args=args), follow=True)
            self.assertNotContains(response, STATEMENT, status_code=response.status_code)

    def lock_the_secret(self):
        """In the running contest the secret problem opens after the other one is solved."""
        self.running.contest_problems.update(limit_problem=1)
        other = create_problem(code="mokhoa", name="Bài mở khóa")
        self.key = create_contest_problem(contest=self.running, problem=other, order=2)

    def unlock_the_secret(self, participation):
        submission = Submission.objects.create(
            user=participation.user, problem=self.key.problem, language=self.python, status="D", result="AC"
        )
        ContestSubmission.objects.create(
            submission=submission, problem=self.key, participation=participation, points=self.key.points
        )

    def read_the_secret(self, user):
        """Where the statement can be read, by everything that shows one."""
        client = self.enter(user)
        pages = {name: reverse(name, args=("kin",)) for name in ("problem_detail", "problem_raw", "problem_submit")}
        pages["contest_raw"] = reverse("contest_raw", args=("dangthi",))
        pages["contest_problem_detail"] = reverse("contest_problem_detail", args=("dangthi", 1))
        found = set()
        for name, page in pages.items():
            cache.clear()
            if STATEMENT in client.get(page, follow=True).content.decode():
                found.add(name)
        with patch("judge.views.problem.HAS_PDF", True), patch("judge.views.problem.DefaultPdfMaker") as maker:
            maker.side_effect = InterruptedError
            try:
                client.get(reverse("problem_pdf", args=("kin",)))
            except InterruptedError:
                found.add("problem_pdf")
        for name, page, token in (
            ("api_1", "/api/app/contest/dangthi/problems/kin/", api_app._create_access_token(user, 60)),
            ("api_2", "/api/app/v2/contest/dangthi/problems/kin/", api_app_v2._create_token(user, 60, "access")),
            ("api_3", "/api/v3/contests/dangthi/problems/kin", api_v3_token._create_token(user, 60, "access")),
            ("client", "/api/v3/client/contests/dangthi/problems/1", api_v3_token._create_token(user, 60, "access")),
        ):
            answer = self.client_class().get(page, HTTP_AUTHORIZATION="Bearer " + token)
            if STATEMENT in json.dumps(answer.json(), ensure_ascii=False):
                found.add(name)
            else:
                self.assertEqual((name, answer.status_code), (name, 403))
        return found

    def test_a_locked_problem_opens_nowhere(self):
        self.lock_the_secret()
        participation = self.join(self.attacker, self.running)
        self.assertEqual(self.read_the_secret(self.attacker), set())
        client = self.enter(self.attacker)
        for name in ("chronological_submissions", "ranked_submissions", "public_solution", "new_problem_ticket"):
            with self.subTest(page=name):
                cache.clear()
                self.assertNotContains(client.get(reverse(name, args=("kin",))), "Bài kín", status_code=404)

        # A contest may also lock a problem that everybody else can read
        for field in ("is_public", "public_description"):
            with self.subTest(field=field):
                setattr(self.secret, field, True)
                self.secret.save()
                self.assertEqual(self.read_the_secret(self.attacker), set())
                setattr(self.secret, field, False)
                self.secret.save()

        self.unlock_the_secret(participation)
        everywhere = {"contest_raw", "contest_problem_detail", "api_1", "api_2", "api_3", "client"}
        self.assertEqual(self.read_the_secret(self.attacker), everywhere | {"problem_raw", "problem_pdf"})

    def test_a_lock_does_not_stop_those_who_made_the_problem(self):
        self.lock_the_secret()
        self.join(self.attacker, self.running)
        self.secret.testers.add(self.attacker.profile)
        self.assertIn("problem_raw", self.read_the_secret(self.attacker))

        self.join(self.boss, self.running)
        self.assertIn("contest_problem_detail", self.read_the_secret(self.boss))

    def test_a_lock_ends_with_the_contest(self):
        self.lock_the_secret()
        now = timezone.now()
        Contest.objects.filter(pk=self.running.pk).update(
            start_time=now - timedelta(days=2), end_time=now - timedelta(days=1)
        )
        self.running.refresh_from_db()
        for virtual in (0, 1):
            with self.subTest(virtual=virtual):
                profile = self.attacker.profile
                profile.current_contest = None
                if virtual:
                    profile.current_contest = create_contest_participation(
                        contest=self.running, user=profile, virtual=virtual
                    )
                profile.save()
                found = self.read_the_secret(self.attacker)
                self.assertLessEqual({"contest_raw", "api_1", "api_2", "api_3", "client"}, found)

    def test_the_problems_of_a_past_contest_stay_open(self):
        client = self.enter(self.attacker)
        self.assertEqual(client.get(reverse("contest_problem_list", args=("daxong",))).status_code, 200)
        self.assertContains(client.get(reverse("contest_raw", args=("daxong",))), STATEMENT)

    def test_a_token_does_not_open_every_problem(self):
        def export(user):
            headers = {"HTTP_AUTHORIZATION": "Bearer " + api_app._create_access_token(user, 60)}
            return self.client.get("/api/problem/kin/", **headers)

        self.assertEqual(export(self.attacker).status_code, 404)
        self.assertEqual(export(self.staff).status_code, 404)
        self.assertEqual(export(self.boss).json()["description"], STATEMENT)

    def test_the_ranking_file_is_for_those_who_may_download_it(self):
        self.join(self.victim, self.running)
        page = reverse("export_excel", args=("dangthi",))
        self.assertNotEqual(self.client.get(page).status_code, 200)
        self.assertEqual(self.enter(self.attacker).get(page).status_code, 403)
        boss = self.enter(self.boss)
        self.assertEqual(boss.get(reverse("export_excel", args=("khongco",))).status_code, 404)

        # Names are only text, also for the program that opens the file
        profile = self.victim.profile
        profile.name = '=HYPERLINK("https://example.com","Bấm")'
        profile.save()
        response = boss.get(page)
        self.assertEqual(response.status_code, 200)
        cell = load_workbook(BytesIO(response.content)).active["B2"]
        self.assertEqual((cell.value, cell.data_type), (profile.name, "s"))

    def test_the_codes_of_groups_are_not_for_everybody(self):
        create_organization(name="lopkin", access_code="MATMA")

        def fetch(user):
            headers = {"HTTP_AUTHORIZATION": "Bearer " + api_app._create_access_token(user, 60)}
            return self.client.get("/api/organization-fixtures/", **headers)

        self.assertEqual(fetch(self.attacker).status_code, 403)
        self.assertEqual(fetch(self.staff).status_code, 403)
        self.assertContains(fetch(self.boss), "MATMA")

    def test_the_submission_list_does_not_name_hidden_problems(self):
        self.submission_of(self.victim)
        own = self.submission_of(self.attacker)
        page = reverse("all_submissions")
        self.assertNotContains(self.client.get(page), "Bài kín")
        response = self.enter(self.attacker).get(page)
        self.assertEqual([submission.id for submission in response.context["submissions"]], [own.id])

    def test_a_hidden_scoreboard_is_not_read_row_by_row(self):
        self.secret.is_public = True
        self.secret.save()
        submission = self.submission_of(self.victim, self.running)
        page = reverse("submission_single_query") + f"?id={submission.id}"
        self.assertEqual(self.enter(self.attacker).get(page).status_code, 404)
        self.assertEqual(self.enter(self.victim).get(page).status_code, 200)
        self.assertEqual(self.enter(self.boss).get(page).status_code, 200)

    def test_solutions_do_not_name_a_hidden_problem(self):
        response = self.enter(self.attacker).get(reverse("public_solution", args=("kin",)))
        self.assertNotContains(response, "Bài kín", status_code=404)


class BecomingSomebodyElseTestCase(AttackTestCase):
    def test_staff_cannot_become_another_person(self):
        client = self.enter(self.staff)
        client.get(reverse("impersonate-start", args=(self.victim.id,)))
        self.assertEqual(client.get(reverse("about")).wsgi_request.user, self.staff)

        client = self.enter(self.boss)
        victim = self.enter(self.victim)
        victim.get(reverse("about"))
        client.get(reverse("impersonate-start", args=(self.victim.id,)))
        self.assertEqual(client.get(reverse("about")).wsgi_request.user, self.victim)
        # That must not log out the person
        cache.clear()
        self.assertEqual(victim.get(reverse("about")).wsgi_request.user, self.victim)

    def test_staff_cannot_take_over_a_superuser(self):
        request = RequestFactory().get("/")
        self.staff.user_permissions.add(Permission.objects.get(codename="change_user"))
        request.user = User.objects.get(pk=self.staff.pk)
        users = admin.site._registry[User]
        self.assertTrue(users.has_change_permission(request, self.victim))
        self.assertFalse(users.has_change_permission(request, self.boss))
        request.user = self.boss
        self.assertTrue(users.has_change_permission(request, create_user(username="sep_hai", is_superuser=True)))

    def test_an_expired_account_stays_outside(self):
        self.attacker.set_password(PASSWORD)
        self.attacker.save()
        login = {"username": self.attacker.username, "password": PASSWORD}
        self.assertEqual(authenticate(**login), self.attacker)
        client = self.enter(self.attacker)
        self.assertTrue(client.get(reverse("about")).wsgi_request.user.is_authenticated)
        token = api_app._create_access_token(self.attacker, 60)

        profile = self.attacker.profile
        profile.expiration_date = timezone.now() - timedelta(days=1)
        profile.save()
        cache.clear()
        self.assertIsNone(authenticate(**login))
        self.client.post(reverse("auth_login"), login)
        self.assertFalse(self.client.get(reverse("about")).wsgi_request.user.is_authenticated)
        # Nor can it stay inside
        self.assertFalse(client.get(reverse("about")).wsgi_request.user.is_authenticated)
        response = self.client.get("/api/app/contests/", HTTP_AUTHORIZATION="Bearer " + token)
        self.assertEqual(response.status_code, 401)

    def test_passwords_cannot_be_guessed_without_end(self):
        self.victim.set_password(PASSWORD)
        self.victim.save()

        def login(password, address):
            client = self.client_class(REMOTE_ADDR=address)
            client.post(reverse("auth_login"), {"username": self.victim.username, "password": password})
            return client.get(reverse("about")).wsgi_request.user.is_authenticated

        self.assertTrue(login(PASSWORD, "192.0.2.1"))
        for attempt in range(10):
            self.assertFalse(login(f"sai{attempt}", "192.0.2.1"))
        self.assertFalse(login(PASSWORD, "192.0.2.1"))
        page = self.client.post(
            reverse("auth_login"), {"username": "nan_nhan", "password": PASSWORD}, REMOTE_ADDR="192.0.2.1"
        )
        self.assertContains(page, "15")
        # The attacker must not be able to lock out the owner, who sits elsewhere
        self.assertTrue(login(PASSWORD, "192.0.2.2"))

        payload = json.dumps({"username": self.victim.username, "password": PASSWORD})
        for page in ("/api/v3/auth/login", "/api/app/auth/login/", "/api/app/v2/auth/login/"):
            response = self.client.post(page, payload, content_type="application/json", REMOTE_ADDR="192.0.2.1")
            self.assertEqual(response.status_code, 429, page)

    def test_the_address_cannot_be_made_up(self):
        request = RequestFactory().get(
            "/", REMOTE_ADDR="192.0.2.9", HTTP_CF_CONNECTING_IP="1.1.1.1", HTTP_X_FORWARDED_FOR="2.2.2.2"
        )
        self.assertEqual(get_client_ip(request), "192.0.2.9")

    def test_tokens_that_ended_stay_ended(self):
        def me(token, version):
            page = {1: "/api/app/contests/", 2: "/api/app/v2/auth/me/", 3: "/api/v3/me"}[version]
            return self.client.get(page, HTTP_AUTHORIZATION="Bearer " + token).status_code

        def log_out(token, version):
            page = {2: "/api/app/v2/auth/logout/", 3: "/api/v3/auth/logout"}[version]
            headers = {"HTTP_AUTHORIZATION": "Bearer " + token}
            self.assertEqual(self.client.post(page, content_type="application/json", **headers).status_code, 200)

        for version, module in ((2, api_app_v2), (3, api_v3_token)):
            with self.subTest(version=version):
                tokens = module._build_token_response(self.attacker)
                self.assertEqual(me(tokens["access_token"], version), 200)
                self.assertEqual(me(tokens["refresh_token"], 1), 401)
                log_out(tokens["access_token"], version)
                for other in (1, 2, 3):
                    self.assertEqual(me(tokens["access_token"], other), 401, other)

        first = api_app._create_access_token(self.attacker, 60)
        second = api_app_v2._build_token_response(self.attacker)["access_token"]
        self.assertEqual((me(first, 1), me(second, 2)), (200, 200))
        self.attacker.set_password("mat-khau-moi")
        self.attacker.save()
        self.assertEqual((me(first, 1), me(second, 1), me(second, 2)), (401, 401, 401))

    def test_nobody_else_makes_accounts_in_bulk(self):
        """The last step was open to all, and its new account replaces the old one of the same name."""
        form = {
            "form-TOTAL_FORMS": 1,
            "form-INITIAL_FORMS": 0,
            "form-0-mshv": "1",
            "form-0-fullname": "Kẻ tấn công",
            "form-0-username": self.boss.username,
            "form-0-email": "ke@example.com",
        }
        for client in (self.client_class(), self.enter(self.attacker), self.enter(self.staff)):
            for name in ("many_user", "create_user_csv", "create_user_confirm", "success_csv_user"):
                with self.subTest(page=name):
                    self.assertEqual(client.get(reverse(name)).status_code, 404)
                    self.assertEqual(client.post(reverse(name), form).status_code, 404)
        self.assertTrue(User.objects.filter(pk=self.boss.pk).exists())
        self.assertEqual(self.enter(self.boss).get(reverse("create_user_csv")).status_code, 200)

    def test_a_picture_does_not_change_who_one_is(self):
        client = self.enter(self.boss)
        picture = {"HTTP_SEC_FETCH_DEST": "image"}
        for address in (reverse("auth_logout"), reverse("impersonate-start", args=(self.attacker.pk,))):
            with self.subTest(address=address):
                self.assertEqual(client.get(address, **picture).status_code, 403)
        self.assertEqual(client.session["_auth_user_id"], str(self.boss.pk))
        self.assertNotIn("_impersonate", client.session)
        client.get(reverse("auth_logout"), HTTP_SEC_FETCH_DEST="document")
        self.assertNotIn("_auth_user_id", client.session)


class ChangingWhatIsNotYoursTestCase(AttackTestCase):
    def test_a_group_admin_answers_only_requests_to_the_own_group(self):
        mine = create_organization(name="cuatoi", admins=("ke_tan_cong",))
        other = create_organization(name="nguoikhac", admins=("nan_nhan",))
        request = OrganizationRequest.objects.create(user=self.attacker.profile, organization=other, state="P")
        answer = {
            "form-TOTAL_FORMS": 1,
            "form-INITIAL_FORMS": 1,
            "form-0-id": request.id,
            "form-0-state": "A",
        }

        def send(user, organization):
            page = reverse("organization_requests_pending", args=(organization.id, organization.slug))
            self.enter(user).post(page, answer)
            request.refresh_from_db()
            return request.state, other.members.filter(id=self.attacker.profile.id).exists()

        self.assertEqual(send(self.attacker, mine), ("P", False))
        self.assertEqual(send(self.victim, other), ("A", True))

    def test_votes_need_a_solution_one_can_see(self):
        self.submission_of(self.attacker, points=self.secret.points, result="AC")
        solution = PublicSolution.objects.create(author=self.victim.profile, problem=self.secret, description="x")
        page = reverse("solution_upvote")
        self.assertEqual(self.enter(self.attacker).post(page, {"id": solution.id}).status_code, 404)

    def test_writing_a_solution_needs_a_login_and_a_contest(self):
        page = reverse("create_public_solution", args=("kin",))
        self.assertEqual(self.client.get(page).status_code, 302)
        client = self.enter(self.attacker)
        self.assertEqual(client.get(page).status_code, 404)
        self.assertEqual(client.get(reverse("create_public_solution", args=("khongco",))).status_code, 404)

    def test_the_script_of_a_solution_does_not_reach_the_reviewer(self):
        solution = PublicSolution.objects.create(
            author=self.attacker.profile, problem=self.secret, description="<script>alert(document.cookie)</script>"
        )
        page = self.enter(self.boss).get(reverse("public_solution_detail", args=("kin", solution.id)))
        self.assertNotContains(page, "<script>alert(document.cookie)")

    def test_the_script_in_a_comment_does_not_reach_the_reader(self):
        Comment.objects.create(
            author=self.attacker.profile, page="c:daxong", body="![x](x){: onerror=alert(document.cookie) }"
        )
        page = self.enter(self.boss).get(reverse("contest_view", args=("daxong",)))
        self.assertContains(page, "comment-body")
        self.assertNotRegex(page.content.decode(), r"<img[^>]*onerror")

    def test_the_buttons_of_the_admin_area_are_for_admins(self):
        """They were open to every visitor, and only opening the address was enough."""
        submission = self.submission_of(self.victim, self.past)
        problem = self.past.contest_problems.get()
        sample = SampleContest.objects.create(key="mau", name="Đề mẫu")
        online = Judge.objects.get()
        actions = {
            "judge_judge_disconnect": (online.pk,),
            "judge_judge_terminate": (online.pk,),
            "judge_contest_rejudge": (self.past.pk, problem.pk),
            "judge_contest_rate_all": (),
            "judge_contest_rate": (self.past.pk,),
            "judge_samplecontest_clone": (sample.pk,),
            "judge_submission_rejudge": (submission.pk,),
        }
        pages = {
            "export_word": (self.past.pk,),
            "judge_samplecontest_pdf": (sample.pk,),
            "judge_update_rate": (),
            "problem_update_stats_all": (),
            "problem_update_stats": (self.secret.pk,),
        }
        contests = Contest.objects.count()
        strangers = (self.client_class(), self.enter(self.attacker), self.enter(self.staff))
        with (
            patch("judge.models.runtime.disconnect_judge") as disconnect,
            patch("judge.models.Submission.judge") as judge,
            patch("judge.admin.contest.rate_contest") as rate,
            patch("judge.admin.problem.update_problem_stats") as stats,
        ):
            for number, client in enumerate(strangers):
                for name, args in {**actions, **pages}.items():
                    with self.subTest(page=name, stranger=number):
                        # The page for the plans of a contest only sends on to the site, which asks again
                        address = reverse("admin:" + name, args=args)
                        for answer in (client.get(address), client.post(address)):
                            self.assertIn(answer.status_code, (302, 403, 405))
                            if answer.status_code == 302 and name != "judge_samplecontest_pdf":
                                self.assertIn("login", answer.url)
            boss = self.enter(self.boss)
            for name, args in actions.items():
                with self.subTest(page=name, stranger="picture"):
                    self.assertEqual(boss.get(reverse("admin:" + name, args=args)).status_code, 405)
            for used in (disconnect, judge, rate.delay, stats.delay):
                used.assert_not_called()
            self.assertEqual(Contest.objects.count(), contests)

            # And for the admin they still work
            for name in ("judge_judge_disconnect", "judge_contest_rejudge", "judge_submission_rejudge"):
                self.assertEqual(boss.post(reverse("admin:" + name, args=actions[name])).status_code, 302)
            disconnect.assert_called_once()
            self.assertEqual(judge.call_count, 2)
            boss.post(reverse("admin:judge_samplecontest_clone", args=(sample.pk,)))
            self.assertEqual(Contest.objects.count(), contests + 1)

    def test_a_rejudge_stays_inside_the_contest(self):
        self.submission_of(self.victim, self.past)
        problem = self.past.contest_problems.get()
        with patch("judge.models.Submission.judge") as judge:
            self.enter(self.boss).post(reverse("admin:judge_contest_rejudge", args=(self.running.pk, problem.pk)))
        judge.assert_not_called()

    def test_the_admin_pages_have_the_buttons(self):
        submission = self.submission_of(self.victim, self.past)
        boss = self.enter(self.boss)
        for page, action, args in (
            ("judge_judge_change", "judge_judge_disconnect", (Judge.objects.get().pk,)),
            ("judge_submission_change", "judge_submission_rejudge", (submission.pk,)),
        ):
            answer = boss.get(reverse("admin:" + page, args=args))
            self.assertContains(answer, 'data-post="%s"' % reverse("admin:" + action, args=args))
            self.assertContains(answer, 'data-csrf="')
        answer = boss.get(reverse("admin:judge_contest_change", args=(self.past.pk,)))
        problem = self.past.contest_problems.get()
        self.assertContains(
            answer, 'data-post="%s"' % reverse("admin:judge_contest_rejudge", args=(self.past.pk, problem.pk))
        )


@patch("judge.models.Submission.judge")
class CheatingInContestsTestCase(AttackTestCase):
    def submit_by_api(self, version, source=SOURCE, language="PY3"):
        page, token = {
            1: ("/api/app/contest/dangthi/problems/kin/submit/", api_app._create_access_token(self.attacker, 60)),
            2: (
                "/api/app/v2/contest/dangthi/problems/kin/submit/",
                api_app_v2._create_token(self.attacker, 60, "access"),
            ),
            3: (
                "/api/v3/contests/dangthi/problems/kin/submit",
                api_v3_token._create_token(self.attacker, 60, "access"),
            ),
        }[version]
        return self.client.post(
            page,
            json.dumps({"language_key": language, "source": source}),
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer " + token,
        )

    def test_the_apis_keep_the_rules_of_the_contest(self, judge):
        self.join(self.attacker, self.running)
        problem = self.running.contest_problems.get()
        for version in (1, 2, 3):
            with self.subTest(version=version):
                Submission.objects.all().delete()
                Contest.objects.filter(pk=self.running.pk).update(forbidden_words="eval", fastio=True)
                problem.max_submissions = 2
                problem.save()

                self.assertEqual(self.submit_by_api(version, "eval(input())").status_code, 400)
                self.assertEqual(self.submit_by_api(version, "int main() {}", "CPP17").status_code, 400)
                self.assertEqual(self.submit_by_api(version, "x" * 70000).status_code, 400)
                self.assertEqual(self.submit_by_api(version, "  ").status_code, 400)

                # A second try is a second submission, it does not wipe the first
                answers = []
                for _ in range(3):
                    answers.append(self.submit_by_api(version))
                    Submission.objects.update(status="D")
                self.assertEqual([answer.status_code for answer in answers], [200, 200, 403])
                self.assertEqual(Submission.objects.count(), 2)
                self.assertNotEqual(answers[0].json()["submission_id"], answers[1].json()["submission_id"])

                self.secret.banned_users.add(self.attacker.profile)
                problem.max_submissions = None
                problem.save()
                self.assertEqual(self.submit_by_api(version).status_code, 403)
                self.secret.banned_users.clear()

    def test_an_exam_still_replaces_the_solution(self, judge):
        Contest.objects.filter(pk=self.running.pk).update(is_exam_contest=True)
        self.join(self.attacker, self.running)
        for version in (1, 2, 3):
            with self.subTest(version=version):
                Submission.objects.all().delete()
                first = self.submit_by_api(version).json()
                Submission.objects.update(status="D")
                second = self.submit_by_api(version, "print(2)").json()
                self.assertEqual(first["submission_id"], second["submission_id"])
                self.assertEqual(Submission.objects.get().source.source, "print(2)")
                if version > 1:
                    self.assertEqual((first["replaced_existing"], second["replaced_existing"]), (False, True))

    def test_the_other_submit_page_keeps_the_rules_too(self, judge):
        self.join(self.attacker, self.running)
        problem = self.running.contest_problems.get()
        page = reverse("problem_submit", args=("kin",))
        client = self.enter(self.attacker)

        def submit(source=SOURCE):
            return client.post(page, {"language": self.python.id, "source": source})

        Contest.objects.filter(pk=self.running.pk).update(forbidden_words="eval")
        submit("eval(input())")
        self.assertEqual(Submission.objects.count(), 0)

        other = create_problem(code="mokhoa")
        create_contest_problem(contest=self.running, problem=other, order=2)
        problem.limit_problem = 1
        problem.save()
        submit()
        self.assertEqual(Submission.objects.count(), 0)

        problem.limit_problem = 0
        problem.save()
        submit()
        self.assertEqual(Submission.objects.count(), 1)

    def test_a_file_does_not_get_around_the_forbidden_words(self, judge):
        Contest.objects.filter(pk=self.running.pk).update(forbidden_words="eval")
        self.join(self.attacker, self.running)
        client = self.enter(self.attacker)
        data = {"language": self.python.id, "submission_file": SimpleUploadedFile("a.py", b"eval(input())")}
        self.assertEqual(client.post(reverse("problem_submit", args=("kin",)), data).status_code, 200)
        self.assertEqual(Submission.objects.count(), 0)

    def test_a_problem_one_may_only_read_takes_no_submissions(self, judge):
        self.secret.public_description = True
        self.secret.save()
        client = self.enter(self.attacker)
        response = client.post(reverse("problem_submit", args=("kin",)), {"language": self.python.id, "source": SOURCE})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Submission.objects.count(), 0)
