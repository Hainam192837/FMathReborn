import re
from io import StringIO

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from judge.jinja2.markdown import fragments_to_tree
from judge.models import WikiPage
from judge.models.tests.util import create_problem, create_user
from judge.views.wiki import read_page


def load(**options):
    output = StringIO()
    call_command("load_wiki", stdout=output, **options)
    return output.getvalue()


class WikiTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.problem = create_problem(code="fmtongdoan", name="Sum of a part", is_public=True)
        cls.secret = create_problem(code="prob4lvc", name="Not to be seen", is_public=False)
        load()

    def test_every_file_is_a_page(self):
        files = list((settings.BASE_DIR / "wiki").glob("*/*.md"))
        self.assertGreater(len(files), 30)
        self.assertEqual(WikiPage.objects.count(), len(files))
        self.assertEqual({page.section for page in WikiPage.objects.all()}, {name for name, _ in WikiPage.SECTIONS})

    def test_every_page_opens_and_its_links_lead_somewhere(self):
        home = self.client.get(reverse("wiki"))
        for page in WikiPage.objects.all():
            with self.subTest(page.slug):
                self.assertContains(home, f'href="{page.get_absolute_url()}"')
                response = self.client.get(page.get_absolute_url())
                self.assertContains(response, page.summary)
                for slug in re.findall(r"\]\(/wiki/([^)]*)/\)", page.content):
                    self.assertTrue(WikiPage.objects.filter(slug=slug).exists(), slug)

    def test_headings_can_be_linked_to(self):
        page = WikiPage.objects.create(
            title="A", slug="a", summary="A", content="## Đếm số\n\nx\n\n## Đếm số\n\n## `f(x)`\n\n## ???\n"
        )
        response = self.client.get(page.get_absolute_url())
        for anchor in ("dem-so", "dem-so-2", "fx", "muc"):
            self.assertContains(response, f'<h2 id="{anchor}">', count=1)
            self.assertContains(response, f'<a href="#{anchor}">', count=1)

    def test_comments_can_go_under_their_code(self):
        code = "int main() {\n    x = a < b;    // beside it\n    // alone\n    y = 1;\n}\n// at the edge\n"
        python = "print(1)    # beside it\n"
        html, _ = read_page(WikiPage(content=f"```cpp\n{code}```\n\n```python\n{python}```\n"))
        blocks = fragments_to_tree(html).findall(".//pre/code")
        # What the copy button takes is still the code as it was written
        self.assertEqual([block.text_content() for block in blocks], [code, python])
        comments = [comment for block in blocks for comment in block.iter("span") if comment.get("class") == "c1"]
        self.assertEqual(
            [(comment.text_content(), comment.get("style")) for comment in comments],
            [
                ("    // beside it\n", "--start:6ch"),
                ("    // alone\n", "--start:4ch"),
                ("// at the edge\n", "--start:0ch"),
                ("    # beside it\n", "--start:2ch"),
            ],
        )

    def test_scripts_in_a_page_do_not_run(self):
        page = WikiPage.objects.create(
            title="A", slug="a", summary="A", content="<script>evil()</script><p onclick='evil()'>x</p>"
        )
        html = self.client.get(page.get_absolute_url()).content.decode()
        self.assertNotIn("<script>evil", html)
        self.assertNotIn("<p onclick", html)

    def test_only_problems_that_the_visitor_may_see(self):
        response = self.client.get(reverse("wiki_page", args=["mang-cong-don"]))
        self.assertContains(response, self.problem.name)
        self.assertNotContains(response, self.secret.name)

    def test_hidden_pages(self):
        WikiPage.objects.filter(slug="kmp").update(visible=False)
        url = reverse("wiki_page", args=["kmp"])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertNotContains(self.client.get(reverse("wiki")), f'href="{url}"')
        self.assertNotContains(self.client.get(reverse("wiki_page", args=["hash-xau"])), 'rel="next"')
        self.assertNotContains(self.client.get("/sitemap.xml?section=wiki"), url)
        editor = create_user(username="wiki_editor", is_staff=True, user_permissions=("change_wikipage",))
        self.client.force_login(editor)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertContains(self.client.get(reverse("wiki")), f'href="{url}"')

    def test_loading_again_keeps_what_was_written_on_the_site(self):
        WikiPage.objects.filter(slug="kmp").update(content="My own words")
        WikiPage.objects.filter(slug="hash-xau").delete()
        self.assertIn("1 pages written", load())
        self.assertEqual(WikiPage.objects.get(slug="kmp").content, "My own words")
        load(overwrite=True)
        self.assertNotEqual(WikiPage.objects.get(slug="kmp").content, "My own words")

    def test_the_address_is_made_from_a_vietnamese_title(self):
        owner = create_user(username="wiki_owner", is_staff=True, is_superuser=True)
        self.client.force_login(owner)

        def add(title, slug=""):
            data = {"title": title, "slug": slug, "section": "tip", "order": 1, "summary": "x", "content": "x"}
            return self.client.post(reverse("admin:judge_wikipage_add"), data)

        self.assertEqual(add("Đường đi Euler").status_code, 302)
        self.assertEqual(WikiPage.objects.get(title="Đường đi Euler").slug, "duong-di-euler")
        self.assertEqual(add("Đường đi Euler", "euler").status_code, 302)
        self.assertEqual(add("Rất dài " * 12).status_code, 302)
        # Taken already, nothing left of it, no title at all
        for title in ("Đường đi Euler", "???", ""):
            response = add(title)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["adminform"].form.errors)
