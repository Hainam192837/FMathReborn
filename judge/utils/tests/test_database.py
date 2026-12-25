from time import time
from unittest import mock

from django.contrib.auth.models import User
from django.core.cache import cache
from django.db import DatabaseError
from django.test import SimpleTestCase, TestCase, TransactionTestCase
from django.urls import reverse
from django.utils.html import escape
from django.utils.http import urlencode

from judge.admin.database import OPEN, OPEN_SECONDS, TRIES
from judge.models import DatabaseChange, Language, License, MiscConfig, Profile
from judge.models.tests.util import create_problem, create_user
from judge.utils import database

PASSWORD = "the-old-Passw0rd"


def page(name, *args, **query):
    url = reverse(f"admin:judge_databasechange_{name}", args=args)
    return f"{url}?{urlencode(query, doseq=True)}" if query else url


def create_owner(username):
    owner = create_user(username=username, is_superuser=True, is_staff=True)
    owner.set_password(PASSWORD)
    owner.save()
    Profile.objects.filter(user=owner).update(super_admin=True)
    return owner


class PagesMixin:
    fixtures = ["language_all.json"]

    def open(self, user=None):
        """Logs the owner in and gives the password that the pages ask for."""
        cache.clear()
        self.client.force_login(user or self.owner)
        response = self.client.post(page("changelist"), {"_password": PASSWORD})
        self.assertRedirects(response, page("changelist"))

    def read_form(self, url):
        """What a browser would send back if nobody touched the form of a row."""
        html = self.client.get(url).content.decode()
        form = {}
        for field in self.client.get(url).context["fields"]:
            name = field["column"].name
            self.assertIn(f'name="d-{name}"', html)
            form[f"v-{name}"] = field["text"].replace("\r\n", "\n").replace("\n", "\r\n")
            form[f"d-{name}"] = field["digest"]
            if field["is_null"]:
                form[f"n-{name}"] = "on"
        return form


class DatabasePagesTestCase(PagesMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = create_owner("db_owner")
        cls.superuser = create_user(username="db_superuser", is_superuser=True, is_staff=True)
        cls.superuser.set_password(PASSWORD)
        cls.superuser.save()
        cls.staff = create_user(username="db_staff", is_staff=True)
        cls.member = create_user(username="db_member")
        cls.config = MiscConfig.objects.create(key="db_key", value="one\r\nline two")

    def setUp(self):
        cache.clear()

    def get_urls(self):
        key = {"k": self.config.pk}
        change = DatabaseChange.objects.create(action="C", table="judge_miscconfig", key=["1"], before={}, after={})
        return [
            page("changelist"),
            page("sql"),
            page("log"),
            page("change", change.pk),
            page("undo", change.pk),
            page("rows", "judge_miscconfig"),
            page("structure", "judge_miscconfig"),
            page("csv", "judge_miscconfig"),
            page("add", "judge_miscconfig"),
            page("row", "judge_miscconfig", **key),
            page("delete", "judge_miscconfig", **key),
        ]

    def test_nobody_but_the_super_admin_gets_in(self):
        sent = {"_password": PASSWORD, "sql": "SELECT 1", "_agreed": "yes", "v-value": "x", "_delete": "1"}
        for user, status in ((self.superuser, 403), (self.staff, 403), (self.member, 302), (None, 302)):
            self.client.logout()
            if user:
                self.client.force_login(user)
            for url in [*self.get_urls(), page("lock")]:
                with self.subTest(user=user and user.username, url=url):
                    self.assertEqual(self.client.get(url).status_code, status)
                    self.assertEqual(self.client.post(url, sent).status_code, status)
        self.assertEqual(MiscConfig.objects.get(pk=self.config.pk).value, "one\r\nline two")

    def test_only_the_super_admin_sees_it_in_the_menu(self):
        for user, times in ((self.owner, 1), (self.superuser, 0), (self.staff, 0)):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertContains(self.client.get(reverse("admin:index")), f'href="{page("changelist")}"', times)

    def test_every_page_asks_for_the_password_first(self):
        self.client.force_login(self.owner)
        for url in self.get_urls():
            with self.subTest(url=url):
                for response in (self.client.get(url), self.client.post(url, {"v-value": "x", "_delete": "1"})):
                    self.assertContains(response, 'name="_password"')
                    self.assertNotContains(response, "line two")
        self.assertTrue(MiscConfig.objects.filter(pk=self.config.pk).exists())
        self.open()
        for url in self.get_urls():
            if "/undo/" not in url:
                with self.subTest(url=url):
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, 200)
                    if "/csv/" not in url:
                        self.assertNotContains(response, 'name="_password"')
        self.client.post(page("lock"))
        self.assertContains(self.client.get(page("changelist")), 'name="_password"')

    def test_wrong_passwords_run_out(self):
        self.client.force_login(self.owner)
        for _n in range(TRIES):
            self.assertContains(self.client.post(page("changelist"), {"_password": "x"}), "errornote")
        self.assertContains(self.client.post(page("changelist"), {"_password": PASSWORD}), "errornote")
        self.assertNotIn(OPEN, self.client.session)
        User.objects.filter(pk=self.owner.pk).update(password="!")
        self.client.force_login(User.objects.get(pk=self.owner.pk))
        self.assertContains(self.client.post(page("changelist"), {"_password": "!"}), "errornote")

    def test_a_form_survives_the_password_running_out(self):
        self.open()
        url = page("row", "judge_miscconfig", k=self.config.pk)
        form = {**self.read_form(url), "v-value": "<new>"}
        session = self.client.session
        session[OPEN] = int(time()) - OPEN_SECONDS - 5
        session.save()
        response = self.client.post(url, form)
        self.assertContains(response, escape("<new>"))
        hidden = dict(response.context["hidden"])
        self.assertEqual(hidden, form)
        self.assertEqual(MiscConfig.objects.get(pk=self.config.pk).value, "one\r\nline two")
        response = self.client.post(url, {**hidden, "_resend": "1", "_password": "x"})
        self.assertEqual(dict(response.context["hidden"]), form)
        self.assertTrue(response.context["resend"])
        self.assertRedirects(self.client.post(url, {**hidden, "_resend": "1", "_password": PASSWORD}), url)
        self.assertEqual(MiscConfig.objects.get(pk=self.config.pk).value, "<new>")

    def test_scripts_and_frames_do_not_get_the_pages(self):
        self.open()
        for value, status in (("empty", 403), ("iframe", 403), ("document", 200)):
            with self.subTest(value=value):
                headers = {"HTTP_SEC_FETCH_DEST": value}
                self.assertEqual(self.client.get(page("changelist"), **headers).status_code, status)
                self.assertEqual(self.client.post(page("sql"), {"sql": ""}, **headers).status_code, status)

    def test_every_table_can_be_opened(self):
        self.open()
        tables = [table["name"] for table in database.list_tables()]
        self.assertIn("judge_problem", tables)
        for name in tables:
            with self.subTest(table=name):
                self.assertEqual(self.client.get(page("rows", name, q="5")).status_code, 200)
                self.assertEqual(self.client.get(page("structure", name)).status_code, 200)

    def test_only_real_names_reach_the_server(self):
        self.open()
        for name in ("nope", "judge_problem`", "judge_problem; DROP TABLE x", "%s", "information_schema.tables"):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(page("rows", name)).status_code, 404)
        query = {"f": "id` OR 1=1 --", "o": "is", "v": "1", "sort": "-id`, SLEEP(9)"}
        response = self.client.get(page("rows", "judge_miscconfig", **query))
        self.assertEqual(len(response.context["rows"]), MiscConfig.objects.count())
        response = self.client.get(page("row", "judge_miscconfig", k=f"{self.config.pk} OR 1=1"))
        self.assertRedirects(response, page("rows", "judge_miscconfig"))

    def test_list(self):
        MiscConfig.objects.bulk_create(MiscConfig(key=f"n{n}", value="100%" if n % 2 else "") for n in range(60))
        MiscConfig.objects.create(key="html", value="<script>alert(1)</script>")
        self.open()

        def keys(**query):
            response = self.client.get(page("rows", "judge_miscconfig", **query))
            self.assertEqual(response.status_code, 200)
            return [row["cells"][1]["text"] for row in response.context["rows"]]

        self.assertEqual(len(keys()), 50)
        self.assertEqual(len(keys(p=2)), 12)
        self.assertEqual(keys(q="100%", sort="-key")[0], "n9")
        self.assertEqual(keys(q="0%_"), [])
        self.assertEqual(keys(f="key", o="is", v="n7"), ["n7"])
        self.assertEqual(len(keys(f="value", o="is", v="")), 30)
        self.assertEqual(keys(f="value", o="null", v=""), [])
        self.assertEqual(keys(f=["value", "key"], o=["is", "has"], v=["", "n1"])[:2], ["n10", "n12"])
        response = self.client.get(page("rows", "judge_miscconfig", q="html"))
        self.assertNotContains(response, "<script>alert(1)")
        self.assertContains(response, escape("<script>alert(1)</script>"))

    def test_secrets_are_covered(self):
        self.open()
        response = self.client.get(page("rows", "auth_user"))
        cells = {
            header["column"].name: cell
            for header, cell in zip(response.context["headers"], response.context["rows"][0]["cells"])
        }
        self.assertTrue(cells["password"]["is_secret"])
        self.assertFalse(cells["username"]["is_secret"])
        html = response.content.decode()
        self.assertNotRegex(html, r">\s*(pbkdf2_|md5\$|argon2)")
        # Nor does a search tell what they start with
        prefix = User.objects.get(pk=self.owner.pk).password[:8]
        self.assertEqual(self.client.get(page("rows", "auth_user", q=prefix)).context["rows"], [])

    def test_saving_an_untouched_form_changes_nothing(self):
        problem = create_problem(code="db_problem", description="a\r\nb\n\n  c", points=0.1)
        self.open()
        for table, key in (
            ("judge_miscconfig", self.config.pk),
            ("judge_problem", problem.pk),
            ("judge_profile", self.member.profile.pk),
            ("auth_user", self.member.pk),
            ("judge_language", Language.objects.first().pk),
        ):
            with self.subTest(table=table):
                url = page("row", table, k=key)
                self.assertRedirects(self.client.post(url, self.read_form(url)), url)
        self.assertFalse(DatabaseChange.objects.exists())

    def test_change_and_undo(self):
        self.open()
        url = page("row", "judge_miscconfig", k=self.config.pk)
        self.client.post(url, {**self.read_form(url), "v-value": "one\r\n100% 'three'\r\n"})
        change = DatabaseChange.objects.get()
        self.assertEqual((change.user, change.action, change.key), (self.owner, "C", [str(self.config.pk)]))
        self.assertEqual(change.before, {"value": "one\r\nline two"})
        self.assertEqual(change.after, {"value": "one\r\n100% 'three'\r\n"})
        self.assertEqual(MiscConfig.objects.get(pk=self.config.pk).value, "one\r\n100% 'three'\r\n")

        self.client.post(page("undo", change.pk))
        self.assertEqual(MiscConfig.objects.get(pk=self.config.pk).value, "one\r\nline two")
        # That was a change too, and the first one is used up
        self.assertEqual(DatabaseChange.objects.count(), 2)
        self.client.post(page("undo", change.pk))
        self.assertEqual(DatabaseChange.objects.count(), 2)
        self.assertEqual(self.client.get(page("undo", change.pk)).status_code, 405)

    def test_undo_does_not_destroy_later_changes(self):
        table = database.get_table("judge_miscconfig")
        key = [str(self.config.pk)]
        change = database.change_row(self.owner, table, key, {"value": "new"})
        MiscConfig.objects.filter(pk=self.config.pk).update(value="newer")
        with self.assertRaises(database.Refused):
            database.undo(self.owner, change)
        self.assertEqual(MiscConfig.objects.get(pk=self.config.pk).value, "newer")
        MiscConfig.objects.filter(pk=self.config.pk).update(value="new")
        change.refresh_from_db()
        self.assertTrue(change.can_be_undone)
        database.undo(self.owner, change)
        self.assertEqual(MiscConfig.objects.get(pk=self.config.pk).value, "one\r\nline two")

    def test_somebody_else_was_faster(self):
        self.open()
        url = page("row", "judge_miscconfig", k=self.config.pk)
        form = {**self.read_form(url), "v-value": "mine"}
        MiscConfig.objects.filter(pk=self.config.pk).update(value="theirs", key="new_key")
        response = self.client.post(url, form)
        self.assertContains(response, "errornote")
        self.assertEqual(MiscConfig.objects.get(pk=self.config.pk).value, "theirs")
        # The form keeps what was typed, and shows what is there now for the rest
        texts = {field["column"].name: field["text"] for field in response.context["fields"]}
        self.assertEqual((texts["value"], texts["key"]), ("mine", "new_key"))
        # Columns that the person did not touch are not in the way, and stay as they are
        MiscConfig.objects.filter(pk=self.config.pk).update(value="one\r\nline two", key="newer_key")
        self.assertRedirects(self.client.post(url, form), url)
        config = MiscConfig.objects.get(pk=self.config.pk)
        self.assertEqual((config.value, config.key), ("mine", "newer_key"))

    def test_null_and_empty(self):
        self.open()
        profile = self.member.profile
        Profile.objects.filter(pk=profile.pk).update(about="text")
        url = page("row", "judge_profile", k=profile.pk)
        self.client.post(url, {**self.read_form(url), "n-about": "on"})
        self.assertIsNone(Profile.objects.get(pk=profile.pk).about)
        form = self.read_form(url)
        del form["n-about"]
        self.client.post(url, form)
        self.assertEqual(Profile.objects.get(pk=profile.pk).about, "")
        # A column without NULL does not take one, whatever the form says
        url = page("row", "judge_miscconfig", k=self.config.pk)
        self.client.post(url, {**self.read_form(url), "n-value": "on"})
        self.assertEqual(MiscConfig.objects.get(pk=self.config.pk).value, "one\r\nline two")

    def test_errors_of_the_server_are_shown(self):
        self.open()
        url = page("row", "judge_miscconfig", k=self.config.pk)
        response = self.client.post(url, {**self.read_form(url), "v-key": "x" * 500})
        self.assertContains(response, "errornote")
        self.assertContains(response, "x" * 500)
        self.assertEqual(MiscConfig.objects.get(pk=self.config.pk).key, "db_key")
        self.assertFalse(DatabaseChange.objects.exists())

    def test_add_copy_delete_and_put_back(self):
        self.open()
        form = {"v-id": "", "v-key": "added", "v-value": "a\r\nb"}
        self.assertEqual(self.client.post(page("add", "judge_miscconfig"), form).status_code, 302)
        added = MiscConfig.objects.get(key="added")
        self.assertEqual(added.value, "a\nb")
        response = self.client.get(page("add", "judge_miscconfig", k=added.pk))
        self.assertEqual([field["text"] for field in response.context["fields"]], ["", "added", "a\nb"])

        chosen = {"row": [f"k={added.pk}", f"k={self.config.pk}", "k=999999"]}
        response = self.client.post(page("delete", "judge_miscconfig"), chosen)
        self.assertEqual(len(response.context["rows"]), 2)
        self.assertTrue(MiscConfig.objects.filter(pk=added.pk).exists())
        self.client.post(page("delete", "judge_miscconfig"), {**chosen, "_delete": "1"})
        self.assertFalse(MiscConfig.objects.filter(pk__in=[added.pk, self.config.pk]).exists())

        change = DatabaseChange.objects.get(action="D", key=[str(self.config.pk)])
        self.client.post(page("undo", change.pk))
        config = MiscConfig.objects.get(pk=self.config.pk)
        self.assertEqual((config.key, config.value), ("db_key", "one\r\nline two"))

    def test_rows_that_others_belong_to_stay(self):
        self.open()
        profile = self.member.profile
        response = self.client.get(page("delete", "auth_user", k=self.member.pk))
        self.assertIn("judge_profile", [item["table"] for item in response.context["pointing"]])
        self.assertNotContains(response, 'name="_delete"')
        sent = {"row": f"k={self.member.pk}", "_delete": "1"}
        self.assertContains(self.client.post(page("delete", "auth_user"), sent), "errornote")
        self.assertTrue(Profile.objects.filter(pk=profile.pk, user=self.member).exists())
        self.assertFalse(DatabaseChange.objects.exists())

    def test_structure(self):
        table = database.get_table("judge_profile")
        self.assertEqual(table.key, ["id"])
        self.assertEqual(table.by_name["user_id"].points_to, ("auth_user", "id"))
        self.assertTrue(table.by_name["super_admin"].is_yes_no)
        self.assertIsNone(database.get_table("JUDGE_PROFILE"))
        self.assertIn(
            ("judge_profile", "user_id"), [p[:2] for p in database.get_pointers(database.get_table("auth_user"))]
        )

    def test_csv(self):
        self.open()
        # The file is read over a connection of its own, which does not see what this test has not committed
        response = self.client.get(page("csv", "django_content_type", f="app_label", o="is", v="auth", sort="model"))
        lines = b"".join(response.streaming_content).decode("utf-8-sig").splitlines()
        self.assertEqual(lines[0], "id,app_label,model")
        self.assertEqual([line.split(",")[2] for line in lines[1:]], ["group", "permission", "user"])
        self.assertIn("attachment", response["Content-Disposition"])

    def test_passwords_are_not_mailed_with_an_error(self):
        self.open()
        with mock.patch("judge.utils.database.list_tables", side_effect=ZeroDivisionError):
            self.client.raise_request_exception = False
            response = self.client.get(page("changelist"))
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.wsgi_request.sensitive_post_parameters, "__ALL__")


class KindOfStatementTestCase(SimpleTestCase):
    def test_kinds(self):
        for sql, kind in (
            ("SELECT 1", database.READ),
            ("  -- why\n/* not */ (select 1)", database.READ),
            ("# x\nwith a as (select 1) select * from a", database.READ),
            ("show tables", database.READ),
            ("update x set y = 1", database.CHANGE),
            ("/* SELECT */ DELETE FROM x", database.CHANGE),
            ("DROP TABLE x", database.OTHER),
            ("ANALYZE DELETE FROM x", database.OTHER),
            ("/*!50000 DROP TABLE x */", database.OTHER),
            ("/*M! DROP TABLE x */", database.OTHER),
            ("SELECTED", database.OTHER),
            ("/* SELECT", database.OTHER),
            ("", database.OTHER),
        ):
            with self.subTest(sql=sql):
                self.assertEqual(database.kind_of(sql), kind)

    def test_line_breaks_do_not_count_as_a_change(self):
        self.assertEqual(database.digest("a\r\nb"), database.digest("a\nb"))
        self.assertNotEqual(database.digest(""), database.digest(None))


class DatabaseSqlTestCase(PagesMixin, TransactionTestCase):
    """Statements run on a connection of their own, which only sees what is committed."""

    def setUp(self):
        self.owner = create_owner("sql_owner")
        License.objects.bulk_create(
            License(key=f"k{n}", link="", name=f"name {n}", display="", icon="", text="") for n in range(5)
        )

    def names(self):
        return list(License.objects.order_by("key").values_list("name", flat=True))

    def test_sql(self):
        self.open()
        before = self.names()

        def run(sql, **more):
            return self.client.post(page("sql"), {"sql": sql, **more})

        response = run("SELECT `key`, name, '100%' FROM judge_license ORDER BY `key`;")
        self.assertEqual(response.context["result"].rows[0], ["k0", "name 0", "100%"])
        with mock.patch("judge.utils.database.RESULT_ROWS", 2):
            result = run("SELECT * FROM judge_license").context["result"]
            self.assertEqual((len(result.rows), result.has_more), (2, True))

        # Nothing that goes wrong is an error of the site, and a second statement never runs
        for sql in (
            "SELECT nope",
            "SELECT 1; DELETE FROM judge_license",
            "UPDATE judge_license SET",
            "DELETE FROM nope",
        ):
            with self.subTest(sql=sql):
                self.assertContains(run(sql), "errornote")
        self.assertEqual(self.names(), before)

        # A change is only tried out first
        sql = "UPDATE judge_license SET name = CONCAT(name, '%') WHERE `key` < 'k3'"
        result = run(sql).context["result"]
        self.assertEqual((result.row_count, result.saved, self.names()), (3, False, before))
        # Somebody agreed to 3 rows, but by now it is another number
        License.objects.filter(key="k2").update(key="k9")
        result = run(sql, _agreed="3").context["result"]
        self.assertEqual((result.row_count, result.saved), (2, False))
        self.assertFalse(DatabaseChange.objects.exists())
        response = run(sql, _agreed="2")
        change = DatabaseChange.objects.get()
        self.assertRedirects(response, page("change", change.pk))
        self.assertEqual((change.action, change.statement, change.row_count), ("S", sql, 2))
        self.assertEqual(self.names()[:3], ["name 0%", "name 1%", "name 3"])
        self.assertFalse(change.can_be_undone)

        # What cannot be tried out only runs after a yes
        create = "CREATE TABLE db_test_table (id INT PRIMARY KEY, half DOUBLE, raw VARBINARY(9))"
        self.assertFalse(run(create).context["result"].saved)
        self.assertIsNone(database.get_table("db_test_table"))
        run(create, _agreed="yes")
        try:
            table = database.get_table("db_test_table")
            change = database.add_row(self.owner, table, {"id": "07", "half": "0.10", "raw": "0x00ff"})
            self.assertEqual((change.key, change.after), (["7"], {"id": "7", "half": "0.1", "raw": "0x00ff"}))
            change = database.change_row(self.owner, table, ["7"], {"id": "8", "raw": None})
            self.assertEqual(change.key, ["8"])
            self.assertEqual(database.undo(self.owner, change).key, ["7"])
            self.assertEqual(database.get_row(table, ["7"])["raw"], b"\x00\xff")
            with self.assertRaises(database.Refused):
                database.change_row(self.owner, table, ["7"], {"raw": "zz"})
        finally:
            run("DROP TABLE db_test_table", _agreed="yes")
        self.assertIsNone(database.get_table("db_test_table"))

        # A statement that fails is not in the log
        count = DatabaseChange.objects.count()
        self.assertContains(run("DROP TABLE nope", _agreed="yes"), "errornote")
        self.assertEqual(DatabaseChange.objects.count(), count)

        response = run("SELECT name FROM judge_license ORDER BY `key` LIMIT 2", _csv="1")
        text = b"".join(response.streaming_content).decode("utf-8-sig")
        self.assertEqual(text.splitlines(), ["name", "name 0%", "name 1%"])

    def test_queries_cannot_write(self):
        with mock.patch("judge.utils.database.kind_of", return_value=database.READ):
            with self.assertRaises(DatabaseError):
                database.run_sql("DELETE FROM judge_license")
        self.assertEqual(len(self.names()), 5)
        with self.assertRaises(ValueError):
            next(database.read_all("DELETE FROM judge_license"))

    def test_files_of_the_server_stay_closed(self):
        # The part of LOAD DATA that this program would answer, not the database server
        with self.assertRaises(DatabaseError):
            database.run_sql(f"LOAD DATA LOCAL INFILE '{__file__}' INTO TABLE judge_license (`key`)", save=True)
        self.assertEqual(len(self.names()), 5)

    def test_the_site_reads_everything_again(self):
        cache.set("page", "old")
        table = database.get_table("judge_license")
        key = [str(License.objects.get(key="k0").pk)]
        database.change_row(self.owner, table, key, {"name": "new"})
        self.assertIsNone(cache.get("page"))


class CacheTestCase(SimpleTestCase):
    def test_logged_out_tokens_stay_logged_out(self):
        stored = [b":1:page", b":1:api_app_v3:blacklist:abc", b":1:database:tries:5"]
        client = mock.Mock(**{"scan_iter.return_value": stored})
        with mock.patch.object(database, "cache") as fake:
            fake._cache.get_client.return_value = client
            database.forget_cached()
        client.delete.assert_called_once_with(b":1:page")
