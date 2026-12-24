import re

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from judge import client_app


def numbers(version):
    return tuple(map(int, version.split(".")))


class ClientAppTestCase(TestCase):
    def test_the_page_links_to_every_file(self):
        response = self.client.get(reverse("download"))
        for system in client_app.FILES:
            self.assertContains(response, f'href="{client_app.download_url(system)}"')
            self.assertContains(response, f'id="{system}"')
        self.assertContains(response, f"Bản {client_app.LATEST}, cho")

    def test_the_menu_leads_to_the_page(self):
        link = f'<a class="site-bar__link" href="{reverse("download")}"'
        self.assertContains(self.client.get(reverse("about")), link, count=1)
        page = self.client.get(reverse("download")).content.decode()
        self.assertRegex(page, re.escape(link) + r'[^>]*aria-current="page"')

    def test_the_workflow_makes_files_with_these_names(self):
        workflow = (settings.BASE_DIR / ".github" / "workflows" / "client.yml").read_text()
        for end in client_app.FILES.values():
            self.assertIn(f"FMath-Code-$version-{end}", workflow)

    def test_the_latest_version_exists(self):
        source = (settings.BASE_DIR / "client" / "src-tauri" / "Cargo.toml").read_text()
        written = re.search(r'^version = "(.+)"', source, re.MULTILINE)[1]
        self.assertLessEqual(numbers(client_app.OLDEST), numbers(client_app.LATEST))
        self.assertLessEqual(numbers(client_app.LATEST), numbers(written))

    def test_programs_learn_where_the_page_is(self):
        versions = self.client.get("/api/v3/client/info").json()["versions"]
        self.assertEqual(versions["latest"], client_app.LATEST)
        self.assertEqual(versions["url"], "http://testserver/download/")
