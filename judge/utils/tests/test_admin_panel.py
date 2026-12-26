from datetime import timedelta

from django.apps import apps
from django.contrib import admin
from django.contrib.admin.models import ADDITION, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.contrib.redirects.models import Redirect
from django.contrib.sites.models import Site
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import NoReverseMatch, reverse
from django.utils import timezone, translation
from django.utils.html import escape, format_html

from judge.admin.cells import kilobytes, result_cell, seconds
from judge.admin_panel import MENU, NOT_IN_MENU, WAITING, get_menu, get_overview
from judge.models import Comment, Language, OrganizationRequest, Submission, SubmissionSource, Ticket, TicketMessage
from judge.models.tests.util import create_contest, create_organization, create_problem, create_user
from judge.templatetags.admin_panel import admin_counts, admin_name, admin_object, admin_objects, admin_text


class CellsTestCase(SimpleTestCase):
    def test_result(self):
        cell = result_cell("AC", "Accepted (AC)")
        self.assertInHTML('<span class="cell cell-ac" aria-hidden="true">AC</span>', cell)
        self.assertIn("Accepted</span>", cell)
        self.assertIn("cell-wa", result_cell("WA", "Wrong Answer"))
        self.assertIn("cell-err", result_cell("TLE", "Time Limit Exceeded"))

    def test_submission_in_the_queue_has_no_code_yet(self):
        cell = result_cell("QU", "Queued (QU)")
        self.assertIn("cell-running", cell)
        self.assertIn("…", cell)

    def test_no_result(self):
        self.assertEqual(result_cell(None, None), "-")
        self.assertEqual(seconds(None), "-")
        self.assertEqual(kilobytes(None), "-")

    def test_names_are_escaped(self):
        self.assertNotIn("<b>", result_cell("AC", "<b>x</b>"))

    def test_units(self):
        with translation.override("en"):
            self.assertEqual(seconds(0.5), "0.50\xa0s")
            self.assertEqual(kilobytes(512), "512\xa0KB")
            self.assertEqual(kilobytes(2048), "2.00\xa0MB")


class AdminNamesTestCase(SimpleTestCase):
    def test_menu_only_names_registered_models(self):
        registered = {model._meta.label for model in admin.site._registry}
        for entry in MENU:
            for label, *_rest in entry:
                with self.subTest(model=label):
                    self.assertIn(label, registered)
        self.assertLessEqual(set(NOT_IN_MENU), registered)

    def test_rows_without_a_name(self):
        nameless = apps.get_model("social_django.Nonce")(pk=3)
        self.assertEqual(str(nameless), "Nonce object (3)")
        self.assertNotIn("object", admin_object(nameless))
        self.assertIn("3", admin_object(nameless))
        self.assertEqual(admin_objects(["Nonce object (3)", ["Vote object (4)"]]), ["3", ["4"]])

    def test_list_of_deleted_rows_stays_escaped(self):
        link = format_html('<a href="/x/">{}</a>', "Nonce object (3) <b>")
        self.assertEqual(admin_objects([link]), ['<a href="/x/">3 &lt;b&gt;</a>'])
        self.assertTrue(hasattr(admin_objects([link])[0], "__html__"))
        self.assertFalse(hasattr(admin_objects(["<b>"])[0], "__html__"))

    def test_deleting_does_not_count_the_tables_between_two_models(self):
        problem = apps.get_model("judge.Problem")
        names = [str(problem._meta.verbose_name_plural), str(problem.types.through._meta.verbose_name_plural)]
        self.assertEqual(admin_counts((name, 2) for name in names), [(names[0], 2)])

    def test_texts(self):
        self.assertEqual(admin_text('<input type="checkbox">'), '<input type="checkbox">')
        with translation.override("en"):
            self.assertEqual(admin_text("time limit"), "Time limit")


class AdminPanelTestCase(TestCase):
    fixtures = ["language_all.json"]

    @classmethod
    def setUpTestData(cls):
        # The owner of the site, who has the site's own flag on top of Django's superuser status
        cls.superuser = create_user(username="panel_superuser", is_superuser=True, is_staff=True)
        cls.superuser.profile.super_admin = True
        cls.superuser.profile.save()
        cls.other_superuser = create_user(username="panel_other_superuser", is_superuser=True, is_staff=True)
        cls.nobody = create_user(username="panel_nobody", is_staff=True)
        cls.sorter = create_user(
            username="panel_sorter", is_staff=True, user_permissions=("change_problemtype", "change_problemgroup")
        )
        cls.helper = create_user(username="panel_helper", is_staff=True, user_permissions=("change_ticket",))
        cls.member = create_user(username="panel_member")

    def request(self, user, path="/admin/"):
        request = RequestFactory().get(path)
        request.user = user
        return request

    def submit(self, days_ago=0, **kwargs):
        submission = Submission.objects.create(
            user=self.member.profile,
            problem=create_problem(code="panelproblem"),
            language=Language.get_python3(),
            **kwargs,
        )
        Submission.objects.filter(pk=submission.pk).update(date=timezone.now() - timedelta(days=days_ago))
        return submission


class MenuTestCase(AdminPanelTestCase):
    def urls(self, menu):
        return {item.url for entry in menu for item in (entry, *entry.children)}

    def entry(self, user, model, path="/admin/"):
        url = reverse("admin:judge_%s_changelist" % model)
        return next(entry for entry in get_menu(self.request(user, path)) if url in self.urls([entry]))

    def test_superuser_reaches_every_model(self):
        expected = {
            reverse("admin:%s_%s_changelist" % (model._meta.app_label, model._meta.model_name))
            for model in admin.site._registry
            if model._meta.label not in NOT_IN_MENU
        }
        menu = get_menu(self.request(self.superuser))
        self.assertEqual(self.urls(menu), expected)
        # Nothing is left over for "Other": a new model has to get its place in MENU.
        self.assertNotIn("fa-ellipsis", [entry.icon for entry in menu])

    def test_menu_follows_the_permissions(self):
        self.assertEqual(get_menu(self.request(self.nobody)), [])
        types, groups, profiles = (
            reverse("admin:judge_%s_changelist" % model) for model in ("problemtype", "problemgroup", "profile")
        )
        # Whoever may open something of the judge also reaches the own profile.
        self.assertEqual(self.urls(get_menu(self.request(self.sorter))), {types, groups, profiles})
        # The first list the person may open takes the place of the one that is missing, with its icon.
        entry = self.entry(self.sorter, "problemtype")
        self.assertEqual((entry.url, entry.icon), (types, "fa-list-check"))
        self.assertEqual([item.url for item in entry.children], [groups])

    def test_system_settings_are_for_the_super_admin(self):
        settings = next(entry for entry in MENU if entry and entry[0][0] == "judge.MiscConfig")
        closed = [label for label, *_rest in settings]
        closed += ["judge.TelegramBackup", "judge.DatabaseChange", "judge.SiteCopy"]
        urls = {
            reverse("admin:%s_%s_changelist" % (model._meta.app_label, model._meta.model_name))
            for model in map(apps.get_model, closed)
        }
        self.assertEqual(len(urls), 10)
        everything = self.urls(get_menu(self.request(self.superuser)))
        self.assertEqual(self.urls(get_menu(self.request(self.other_superuser))), everything - urls)
        redirect = Redirect.objects.create(site=Site.objects.get_current(), old_path="/a", new_path="/b")
        page = reverse("admin:redirects_redirect_changelist")
        urls |= {page + "add/", page + "%d/change/" % redirect.pk, page + "%d/delete/" % redirect.pk}
        helper = create_user(
            username="panel_config",
            is_staff=True,
            user_permissions=("change_miscconfig", "add_redirect", "change_redirect", "delete_redirect"),
        )
        for user, status in ((self.superuser, 200), (self.other_superuser, 403), (helper, 403)):
            self.client.force_login(user)
            for url in urls:
                with self.subTest(user=user.username, url=url):
                    self.assertEqual(self.client.get(url).status_code, status)
        self.client.force_login(self.other_superuser)
        data = {"action": "delete_selected", "_selected_action": redirect.pk, "post": "yes"}
        self.assertEqual(self.client.post(page, data).status_code, 403)
        self.assertTrue(Redirect.objects.filter(pk=redirect.pk).exists())

    def test_current_page_is_marked(self):
        url = reverse("admin:judge_problemgroup_changelist")
        entry = self.entry(self.sorter, "problemgroup", url)
        self.assertFalse(entry.current)
        self.assertTrue(entry.open)
        self.assertTrue(entry.children[0].current)

    def test_waiting_things_are_counted_where_the_person_may_look(self):
        ticket = Ticket.objects.create(
            title="Help",
            user=self.member.profile,
            content_type=ContentType.objects.get_for_model(self.member),
            object_id=self.member.pk,
        )
        self.assertEqual(self.entry(self.helper, "ticket").waiting, 1)
        self.assertEqual(sum(entry.waiting_inside for entry in get_menu(self.request(self.sorter))), 0)
        Ticket.objects.filter(pk=ticket.pk).update(is_open=False)
        self.assertEqual(self.entry(self.helper, "ticket").waiting, 0)

    def test_popups_have_no_menu(self):
        self.client.force_login(self.superuser)
        url = reverse("admin:judge_problemtype_add")
        self.assertContains(self.client.get(url), 'class="adm-side')
        self.assertNotContains(self.client.get(url, {"_popup": 1}), 'class="adm-side')


class OverviewTestCase(AdminPanelTestCase):
    def test_empty_site(self):
        for user in (self.superuser, self.nobody, self.sorter, self.helper):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)

    def test_only_shows_what_the_person_may_open(self):
        self.submit(status="D", result="AC")
        overview = get_overview(self.request(self.nobody))
        self.assertEqual(overview["create"], [])
        self.assertEqual(overview["waiting"], [])
        for key in ("judges", "activity", "contests", "users"):
            self.assertNotIn(key, overview)

    def test_others_do_not_see_the_log_of_everybody(self):
        for user in (self.superuser, self.helper):
            LogEntry.objects.log_action(
                user.pk, ContentType.objects.get_for_model(user).pk, user.pk, str(user), ADDITION
            )
        self.assertEqual({entry.user for entry in get_overview(self.request(self.helper))["log"]}, {self.helper})
        self.assertEqual(len(get_overview(self.request(self.superuser))["log"]), 2)
        self.assertEqual(list(get_overview(self.request(self.other_superuser))["log"]), [])

    def test_submissions_by_day(self):
        accepted = self.submit(status="D", result="AC")
        self.submit(status="D", result="WA")
        grading = self.submit(status="G")
        self.submit(days_ago=1, status="D", result="TLE")
        self.submit(days_ago=30, status="D", result="AC")
        overview = get_overview(self.request(self.superuser))
        today, yesterday = overview["activity"][:2]
        self.assertEqual((today["total"], today["accepted"], yesterday["total"]), (3, 1, 1))
        self.assertEqual(overview["activity_total"], 4)
        self.assertEqual(overview["queue"], 1)
        # The newest one comes first.
        self.assertEqual([cell["class"] for cell in today["cells"]], ["cell-running", "cell-wa", "cell-ac"])
        self.assertEqual([today["cells"][0]["submission"], today["cells"][-1]["submission"]], [grading, accepted])
        self.client.force_login(self.superuser)
        self.assertContains(self.client.get(reverse("admin:index")), "panelproblem")

    def test_waiting_links_open_the_same_rows(self):
        self.submit(status="IE", result="IE")
        self.submit(status="D", result="AC")
        organization = create_organization(name="panel")
        for state in "PAR":
            OrganizationRequest.objects.create(
                user=self.member.profile, organization=organization, state=state, reason="x"
            )
        waiting = {item["label"]: item for item in get_overview(self.request(self.superuser))["waiting"]}
        self.assertEqual(set(waiting), {"judge.Submission", "judge.OrganizationRequest"})
        self.client.force_login(self.superuser)
        for label, item in waiting.items():
            with self.subTest(model=label):
                self.assertEqual(item["count"], 1)
                self.assertEqual(self.client.get(item["url"]).context["cl"].result_count, 1)

    def test_every_waiting_filter_exists(self):
        self.client.force_login(self.superuser)
        for model, query, *_rest in WAITING:
            with self.subTest(model=model._meta.label):
                url = reverse("admin:judge_%s_changelist" % model._meta.model_name)
                # Django sends unknown filters away with a redirect.
                self.assertEqual(self.client.get("%s?%s" % (url, query)).status_code, 200)

    def test_contests_and_judges(self):
        live = create_contest(key="panellive")
        create_contest(
            key="panelover",
            start_time=timezone.now() - timedelta(days=3),
            end_time=timezone.now() - timedelta(days=2),
        )
        overview = get_overview(self.request(self.superuser))
        self.assertEqual([item["contest"] for item in overview["contests"]], [live])
        self.assertEqual((overview["judges"], overview["judges_online"]), ([], 0))


class AdminPagesTestCase(AdminPanelTestCase):
    def test_lists_and_add_pages_open(self):
        """With empty tables too: the list of submissions used to fail as long as there was none."""
        self.client.force_login(self.superuser)
        request = self.request(self.superuser)
        for model, model_admin in admin.site._registry.items():
            name = "admin:%s_%s_%%s" % (model._meta.app_label, model._meta.model_name)
            with self.subTest(model=model._meta.label, page="list"):
                self.assertContains(self.client.get(reverse(name % "changelist")), escape(admin_name(model._meta)))
            with self.subTest(model=model._meta.label, page="add"):
                try:
                    url = reverse(name % "add")
                except NoReverseMatch:
                    continue
                allowed = model_admin.has_add_permission(request)
                self.assertEqual(self.client.get(url).status_code, 200 if allowed else 403)

    def test_edit_history_and_delete_pages_open(self):
        submission = self.submit(status="D", result="AC", time=0.1, memory=2048)
        SubmissionSource.objects.create(submission=submission, source="print(1)")
        ticket = Ticket.objects.create(
            title="Help me",
            user=self.member.profile,
            content_type=ContentType.objects.get_for_model(submission.problem),
            object_id=submission.problem.pk,
        )
        TicketMessage.objects.create(ticket=ticket, user=self.member.profile, body="A question")
        comment = Comment.objects.create(page="p:panelproblem", author=self.member.profile, body="Hello")
        self.client.force_login(self.superuser)
        for obj in (submission, submission.problem, ticket, comment, create_contest(key="panelpages"), self.member):
            name = "admin:%s_%s_%%s" % (obj._meta.app_label, obj._meta.model_name)
            for page in ("change", "history", "delete"):
                with self.subTest(model=obj._meta.label, page=page):
                    response = self.client.get(reverse(name % page, args=[obj.pk]))
                    self.assertEqual(response.status_code, 200)
                    self.assertNotContains(response, "%s object (" % obj._meta.object_name)

    def test_names_of_rows(self):
        submission = self.submit()
        with translation.override("en"):
            self.assertEqual(
                str(submission), "Submission %d of %s by panel_member" % (submission.pk, submission.problem)
            )
            self.assertEqual(str(SubmissionSource(submission=submission)), "Source of %s" % submission)
            self.assertEqual(str(Comment(page="b:1", author=self.member.profile)), "Comment by panel_member on b:1")
        self.assertEqual(str(Ticket(title="Help me")), "Help me")
        message = str(TicketMessage(user=self.member.profile, body="x" * 200))
        self.assertTrue(message.startswith("panel_member: xxx"))
        self.assertLess(len(message), 100)

    def test_login_page(self):
        response = self.client.get(reverse("admin:index"), follow=True)
        self.assertContains(response, 'id="login-form"')
        self.assertNotContains(response, 'class="adm-side')
