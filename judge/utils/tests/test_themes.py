import re

from django.conf import settings
from django.contrib.admin.models import LogEntry
from django.contrib.sites.models import Site
from django.core import mail
from django.template.loader import render_to_string
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from judge.models import MiscConfig
from judge.models.tests.util import create_user
from judge.themes import CONFIG_KEY, DEFAULT_THEME, PREVIEW_SESSION_KEY, THEMES, THEMES_BY_SLUG, get_active_theme
from judge.utils.ranking_image import draw_scoreboard


class ThemeFilesTestCase(SimpleTestCase):
    def test_every_modern_theme_has_its_stylesheet(self):
        folder = settings.BASE_DIR / "resources" / "themes"
        index = (folder / "index.css").read_text()
        for theme in THEMES:
            if theme.modern:
                with self.subTest(theme=theme.slug):
                    self.assertIn("[data-theme='%s']" % theme.slug, (folder / ("%s.css" % theme.slug)).read_text())
                    self.assertIn("%s.css" % theme.slug, index)

    def test_every_preloaded_font_exists(self):
        for theme in THEMES:
            for font in theme.fonts:
                with self.subTest(theme=theme.slug, font=font):
                    self.assertTrue((settings.BASE_DIR / "resources" / "fonts" / font).is_file())

    def test_maintenance_page_needs_nothing_but_static_files(self):
        # nginx sends this page while Django is stopped, see RENDER in deploy/clone/fmath_server.py
        for theme in THEMES:
            with self.subTest(theme=theme.slug):
                page = render_to_string("maintenance.html", {"theme": theme, "version": "1"})
                self.assertIn("<title>FMath đang bảo trì</title>", page)
                self.assertIn('data-theme="%s"' % theme.slug, page)
                links = re.findall(r'(?:href|src)="([^"]+)"', page)
                self.assertTrue(links)
                self.assertEqual([link for link in links if not link.startswith(settings.STATIC_URL)], [])

    def test_scoreboard_picture_uses_the_colors_of_the_theme(self):
        row = {"rank": 1, "name": "An", "username": "", "score": "100", "time": "0:01", "disqualified": False}
        row["cells"] = [("full-score", "100")]
        for theme in THEMES:
            with self.subTest(theme=theme.slug):
                image = draw_scoreboard("Contest", "", [[row]], ["A"], "", theme.picture)
                self.assertEqual("#%02x%02x%02x" % image.getpixel((0, 0)), theme.picture.background)


class SiteThemeTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = create_user(username="theme_superuser", is_superuser=True, is_staff=True)
        cls.designer = create_user(
            username="theme_designer", is_staff=True, user_permissions=("change_sitetheme",)
        )
        cls.staff = create_user(username="theme_staff", is_staff=True)
        cls.visitor = create_user(username="theme_visitor")

    def url(self, name, *args):
        return reverse("admin:judge_sitetheme_" + name, args=args)

    def assertSiteWears(self, slug, client=None):
        response = (client or self.client_class()).get(reverse("about"))
        self.assertContains(response, 'data-theme="%s"' % slug)

    def test_default_theme(self):
        self.assertEqual(get_active_theme(), DEFAULT_THEME)
        self.assertSiteWears(DEFAULT_THEME.slug)

    def test_a_theme_that_was_removed_falls_back_to_the_default(self):
        MiscConfig.objects.create(key=CONFIG_KEY, value="gone")
        self.assertEqual(get_active_theme(), DEFAULT_THEME)

    def test_activate(self):
        self.client.force_login(self.designer)
        for slug in ("mono", "finish"):
            response = self.client.post(self.url("activate", slug))
            self.assertRedirects(response, self.url("changelist"))
            self.assertEqual(get_active_theme(), THEMES_BY_SLUG[slug])
            self.assertSiteWears(slug)
        self.assertEqual(MiscConfig.objects.filter(key=CONFIG_KEY).count(), 1)
        self.assertEqual(LogEntry.objects.filter(user=self.designer).count(), 2)

    def test_only_a_form_can_activate(self):
        self.client.force_login(self.superuser)
        for name in ("activate", "try"):
            self.assertEqual(self.client.get(self.url(name, "mono")).status_code, 405)
        self.assertEqual(get_active_theme(), DEFAULT_THEME)

    def test_unknown_theme(self):
        self.client.force_login(self.superuser)
        self.assertEqual(self.client.post(self.url("activate", "nope")).status_code, 404)
        self.assertEqual(self.client.post(self.url("try", "nope")).status_code, 404)
        self.assertEqual(self.client.get(self.url("sample", "nope")).status_code, 404)

    def test_permission_is_needed(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url("changelist")).status_code, 403)
        self.assertEqual(self.client.get(self.url("sample", "mono")).status_code, 403)
        self.assertEqual(self.client.post(self.url("activate", "mono")).status_code, 403)
        self.assertEqual(self.client.post(self.url("try", "mono")).status_code, 403)
        self.client.force_login(self.visitor)
        self.assertEqual(self.client.post(self.url("activate", "mono")).status_code, 302)
        self.assertEqual(get_active_theme(), DEFAULT_THEME)

    def test_trying_a_theme_out_changes_nothing_for_others(self):
        self.client.force_login(self.designer)
        self.assertRedirects(self.client.post(self.url("try", "pop")), reverse("home"), fetch_redirect_response=False)
        self.assertSiteWears("pop", self.client)
        self.assertSiteWears(DEFAULT_THEME.slug)
        self.assertContains(self.client.get(reverse("about")), "theme-trial")

        self.client.post(self.url("leave"))
        self.assertSiteWears(DEFAULT_THEME.slug, self.client)

    def test_activating_ends_the_trial(self):
        self.client.force_login(self.designer)
        self.client.post(self.url("try", "pop"))
        self.client.post(self.url("activate", "pop"))
        self.assertNotContains(self.client.get(reverse("about")), "theme-trial")
        self.assertSiteWears("pop")

    def test_a_trial_ends_with_the_permission(self):
        for user in (self.staff, self.visitor):
            self.client.force_login(user)
            session = self.client.session
            session[PREVIEW_SESSION_KEY] = "pop"
            session.save()
            self.assertSiteWears(DEFAULT_THEME.slug, self.client)

    def test_next_stays_on_this_site(self):
        self.client.force_login(self.designer)
        response = self.client.post(self.url("activate", "mono"), {"next": "/problems/"})
        self.assertRedirects(response, "/problems/", fetch_redirect_response=False)
        response = self.client.post(self.url("activate", "mono"), {"next": "https://example.com/"})
        self.assertRedirects(response, self.url("changelist"))

    def test_other_settings_cannot_be_opened_from_here(self):
        config = MiscConfig.objects.create(key="analytics", value="<script></script>")
        self.client.force_login(self.designer)
        page = self.url("changelist")
        for path in ("add/", "%d/" % config.id, "%d/change/" % config.id, "%d/delete/" % config.id):
            self.assertEqual(self.client.get(page + path).status_code, 404)

    def test_page_shows_every_theme(self):
        self.client.force_login(self.designer)
        response = self.client.get(self.url("changelist"))
        for theme in THEMES:
            self.assertContains(response, self.url("sample", theme.slug))
            sample = self.client.get(self.url("sample", theme.slug))
            self.assertContains(sample, 'data-theme="%s"' % theme.slug)
            self.assertEqual(sample["X-Frame-Options"], "SAMEORIGIN")

    def test_emails_follow_the_theme(self):
        MiscConfig.objects.create(key=CONFIG_KEY, value="pop")
        colors = THEMES_BY_SLUG["pop"].mail
        # Through the real pages, because each of them gives its email a different set of variables.
        password = "chim-hai-au-2026"
        form = {"username": "theme_newcomer", "email": "newcomer@example.com", "name": "New Comer"}
        form.update(timezone=settings.DEFAULT_USER_TIME_ZONE, password1=password, password2=password)
        self.assertEqual(self.client.post(reverse("registration_register"), form).status_code, 302)
        self.assertEqual(self.client.post(reverse("password_reset"), {"email": form["email"]}).status_code, 302)

        self.assertEqual(len(mail.outbox), 2)
        for message, site_name in zip(mail.outbox, (settings.SITE_NAME, Site.objects.get_current().name)):
            with self.subTest(subject=message.subject):
                html = message.alternatives[0][0]
                self.assertIn("font-weight:bold\">%s</p>" % site_name, html)
                for color in (colors.header, colors.on_header, colors.button, colors.on_button, colors.link):
                    self.assertIn(color, html)
