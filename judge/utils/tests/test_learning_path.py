from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from judge.models import PathStage, WikiPage
from judge.models.tests.util import (
    create_problem,
    create_problem_group,
    create_problem_type,
    create_solution,
    create_submission,
    create_user,
)
from judge.utils.learning_path import get_last_problem_id, get_next, get_path, get_similar_problem


class LearningPathTestCase(TestCase):
    fixtures = ["language_all.json"]

    @classmethod
    def setUpTestData(cls):
        cls.user = create_user(username="student")
        easy, hard = create_problem_group("1. easy"), create_problem_group("2. hard")
        # Not in the order of their points
        cls.problems = {
            code: create_problem(code=code, name=f"Problem {code}", points=points, group=group, is_public=public)
            for code, points, group, public in (
                ("later", 9, hard, True),
                ("second", 3, easy, True),
                ("first", 1, easy, True),
                ("secret", 2, easy, False),
                ("alone", 9, hard, True),
            )
        }
        cls.page = WikiPage.objects.create(title="Loops", slug="loops", summary="A", content="A")
        cls.loops = cls.add_stage("Loops", "Start", 10, "second", "first", "secret")
        cls.loops.pages.add(cls.page)
        cls.graphs = cls.add_stage("Graphs", "End", 30, "later")
        cls.hidden = cls.add_stage("Flows", "End", 20, "alone", visible=False)

    @classmethod
    def add_stage(cls, title, part, order, *codes, visible=True):
        stage = PathStage.objects.create(
            title=title, slug=title.lower(), part=part, order=order, summary=f"All about {title}", visible=visible
        )
        stage.problems.set([cls.problems[code] for code in codes])
        return stage

    def setUp(self):
        cache.clear()

    def solve(self, code, result="AC"):
        submission = create_submission(self.user, self.problems[code], result)
        cache.clear()
        return submission

    def get_next(self):
        path = get_path(self.user.profile)
        found = get_next(path, get_last_problem_id(self.user.profile, path))
        return found and (found[0].stage.title, found[1].code)

    def test_problems_go_from_easy_to_hard(self):
        self.assertEqual(
            [(step.number, step.stage.title, [p.code for p in step.problems]) for step in get_path()],
            [(1, "Loops", ["first", "second"]), (2, "Graphs", ["later"])],
        )
        self.assertEqual([step.stage.title for step in get_path(with_hidden=True)], ["Loops", "Flows", "Graphs"])

    def test_the_next_problem(self):
        self.assertEqual(self.get_next(), ("Loops", "first"))
        # Somebody who starts in the middle goes on from there
        self.solve("second", "WA")
        self.assertEqual(self.get_next(), ("Loops", "second"))
        self.solve("second")
        self.assertEqual(self.get_next(), ("Loops", "first"))
        self.solve("later")
        self.assertEqual(self.get_next(), ("Loops", "first"))
        self.solve("first")
        self.assertIsNone(self.get_next())

    def test_the_path_shows_how_far_somebody_is(self):
        url = reverse("learning_path")
        response = self.client.get(url)
        self.assertContains(response, 'href="/problem/first"')
        self.assertContains(response, reverse("learning_stage", args=["loops"]))
        self.assertNotContains(response, "Problem secret")
        self.assertNotContains(response, "Flows")
        self.assertNotContains(response, "path-stage__count")

        self.solve("first")
        self.client.force_login(self.user)
        response = self.client.get(url)
        self.assertContains(response, '<span class="path-stage__count">1/2</span>', html=True)
        self.assertEqual((response.context["solved"], response.context["total"]), (1, 3))
        self.assertEqual(response.context["next"][1].code, "second")

    def test_a_stage_has_its_pages_and_problems(self):
        response = self.client.get(reverse("learning_stage", args=["loops"]))
        self.assertContains(response, self.page.get_absolute_url())
        self.assertContains(response, "Problem second")
        self.assertNotContains(response, "Problem secret")
        self.assertEqual(response.context["after"].stage, self.graphs)
        self.assertContains(self.client.get(self.page.get_absolute_url()), self.loops.get_absolute_url())

    def test_formulas_stand_after_the_pages_about_the_topic(self):
        formulas = WikiPage.objects.create(
            title="Sums", slug="sums", summary="A", content="A", section=WikiPage.FORMULA, order=1
        )
        arrays = WikiPage.objects.create(title="Arrays", slug="arrays", summary="A", content="A", order=2)
        self.loops.pages.add(formulas, arrays)
        response = self.client.get(self.loops.get_absolute_url())
        self.assertEqual(response.context["pages"], [self.page, arrays, formulas])

    def test_a_hidden_stage_is_only_there_for_its_editors(self):
        url = self.hidden.get_absolute_url()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(reverse("learning_stage", args=["nothing"])).status_code, 404)
        self.client.force_login(create_user(username="editor", user_permissions=("change_pathstage",)))
        self.assertContains(self.client.get(url), "All about Flows")
        self.assertContains(self.client.get(reverse("learning_path")), "Flows")

    def test_the_result_page_leads_on(self):
        create_solution(
            problem=self.problems["first"], is_public=True, publish_on=timezone.now() - timedelta(days=1), content="A"
        )
        self.client.force_login(self.user)
        response = self.client.get(reverse("submission_status", args=[self.solve("first").id]))
        self.assertEqual(response.context["next_step"]["problem"].code, "second")
        self.assertContains(response, reverse("problem_editorial", args=["first"]))
        self.assertContains(response, self.loops.get_absolute_url())

        # First this one, then the next
        response = self.client.get(reverse("submission_status", args=[self.solve("second", "WA").id]))
        self.assertIsNone(response.context["next_step"]["problem"])

    def test_outside_of_the_path_comes_a_problem_with_the_same_topic(self):
        topic = create_problem_type("graphs")
        self.problems["alone"].types.set([topic])
        self.problems["later"].types.set([topic])
        self.client.force_login(self.user)
        response = self.client.get(reverse("submission_status", args=[self.solve("alone").id]))
        self.assertEqual(response.context["next_step"]["problem"].code, "later")

    def test_a_similar_problem_is_not_easier(self):
        topic = create_problem_type("graphs")
        for problem in self.problems.values():
            problem.types.set([topic])
        self.assertEqual(get_similar_problem(self.problems["second"], self.user.profile).code, "alone")
        self.solve("alone")
        self.assertEqual(get_similar_problem(self.problems["second"], self.user.profile).code, "later")
        self.assertIsNone(get_similar_problem(create_problem(code="top", points=99), self.user.profile))

    def test_the_list_of_problems_starts_with_the_easy_ones(self):
        def get_codes(**query):
            return [problem.code for problem in self.client.get(reverse("problem_list"), query).context["problems"]]

        self.assertEqual(get_codes(), ["first", "second", "alone", "later"])
        self.assertEqual(get_codes(order="-group"), ["alone", "later", "second", "first"])

    def test_the_address_of_a_stage_comes_from_its_title(self):
        self.client.force_login(create_user(username="boss", is_superuser=True, is_staff=True))
        response = self.client.post(
            reverse("admin:judge_pathstage_add"),
            {
                "title": "Đường đi ngắn nhất",
                "part": "End",
                "order": 40,
                "visible": "on",
                "summary": "A",
                "pages": [self.page.id],
                "problems": [self.problems["later"].id],
            },
        )
        self.assertRedirects(response, reverse("admin:judge_pathstage_changelist"))
        stage = PathStage.objects.get(slug="duong-di-ngan-nhat")
        self.assertEqual(list(stage.problems.all()), [self.problems["later"]])
