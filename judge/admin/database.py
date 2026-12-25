import csv
from datetime import UTC, datetime
from functools import wraps
from time import time

from django.contrib import admin, messages
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import DatabaseError
from django.http import Http404, HttpResponseRedirect, QueryDict, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.template.defaultfilters import date
from django.template.response import TemplateResponse
from django.urls import NoReverseMatch, path, reverse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.http import urlencode
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from judge.admin_panel import MODEL_NAMES
from judge.backup import newest_dump
from judge.models import DatabaseChange
from judge.utils import database

OPEN = "database_open"  # in the session: when the person last did something here after giving the password
OPEN_SECONDS = 30 * 60
TRIES, TRIES_SECONDS = 5, 15 * 60
PAGE_ROWS = 50
CELL_TEXT = 80
MAX_KEYS = 200

OPERATOR_NAMES = {
    "is": "=",
    "has": gettext_lazy("contains"),
    "not": "≠",
    "gt": ">",
    "lt": "<",
    "null": gettext_lazy("is NULL"),
    "set": gettext_lazy("is not NULL"),
}


class Echo:
    """What csv writes to: hands each line on instead of keeping it."""

    def write(self, line):
        return line


def table_title(model):
    """What the rows of a table are, in the words of the rest of the admin area."""
    if model is None:
        return ""
    if model._meta.auto_created:
        ends = [field.related_model for field in model._meta.local_fields if field.related_model]
        return " ↔ ".join(table_title(end) for end in ends)
    name = str(MODEL_NAMES.get(model._meta.label) or model._meta.verbose_name_plural)
    return name[:1].upper() + name[1:]


class DatabaseAdmin(admin.ModelAdmin):
    """
    Every table of the database, for the super admin only (see super_admin_only). The model is the log of what is
    changed here.
    """

    # ---------- Who gets in ----------

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    has_module_permission = has_change_permission = has_view_permission

    def get_urls(self):
        def page(route, view, name, **kwargs):
            view = self.admin_site.admin_view(self.guard(view, **kwargs))
            return path(route, view, name=f"judge_databasechange_{name}")

        # The usual edit pages stay out on purpose: nobody may rewrite the log
        return [
            page("", self.tables_view, "changelist"),
            page("sql/", self.sql_view, "sql"),
            page("lock/", self.lock_view, "lock", ask=False),
            page("log/", self.log_view, "log"),
            page("log/<int:pk>/", self.change_view, "change"),
            page("log/<int:pk>/undo/", self.undo_view, "undo"),
            page("table/<str:name>/", self.rows_view, "rows"),
            page("table/<str:name>/structure/", self.structure_view, "structure"),
            page("table/<str:name>/csv/", self.csv_view, "csv"),
            page("table/<str:name>/add/", self.add_view, "add"),
            page("table/<str:name>/row/", self.row_view, "row"),
            page("table/<str:name>/delete/", self.delete_view, "delete"),
        ]

    def guard(self, view, ask=True):
        @wraps(view)
        @sensitive_post_parameters()  # or a page that fails would mail them to the admins
        def guarded(request, *args, **kwargs):
            if not self.has_change_permission(request):
                raise PermissionDenied()
            # A script on another page of the site, planted by somebody who may write HTML, would run with the rights
            # of whoever opens it. It can fetch pages or put them in a frame, but not pass as a page being opened.
            if request.headers.get("Sec-Fetch-Dest", "document") != "document":
                raise PermissionDenied()
            idle = time() - request.session.get(OPEN, 0)
            if ask and idle > OPEN_SECONDS:
                answer = self.ask_password(request)
                if answer is not None:
                    return answer
            elif ask and idle > 60:
                request.session[OPEN] = int(time())
            return view(request, *args, **kwargs)

        return guarded

    def ask_password(self, request):
        """
        The page that asks for the password again. It sends along whatever was posted, so that a form that was open for
        too long is not lost. Returns None if the page that the person wanted can go ahead.
        """
        problem = ""
        if not request.user.has_usable_password():
            problem = _("Your account has no password yet. Set one first.")
        elif "_password" in request.POST:
            tries = f"database:tries:{request.user.pk}"
            cache.add(tries, 0, TRIES_SECONDS)
            if cache.incr(tries) > TRIES:
                problem = _("Too many wrong passwords. Try again in 15 minutes.")
            elif request.user.check_password(request.POST["_password"]):
                cache.delete(tries)
                request.session[OPEN] = int(time())
                return None if "_resend" in request.POST else HttpResponseRedirect(request.get_full_path())
            else:
                problem = _("That is not your password.")
        hidden = [
            (name, value)
            for name, values in request.POST.lists()
            for value in values
            if name not in ("csrfmiddlewaretoken", "_password", "_resend")
        ]
        resend = request.method == "POST" and ("_password" not in request.POST or "_resend" in request.POST)
        return self.render(request, "unlock", title=_("Database"), problem=problem, hidden=hidden, resend=resend)

    @method_decorator(require_POST)
    def lock_view(self, request):
        request.session.pop(OPEN, None)
        return HttpResponseRedirect(reverse("admin:index"))

    # ---------- Helpers ----------

    def render(self, request, template, **context):
        context = {**self.admin_site.each_context(request), "opts": self.model._meta, **context}
        return TemplateResponse(request, f"admin/judge/databasechange/{template}.html", context)

    def get_table(self, name):
        table = database.get_table(name)
        if table is None:
            raise Http404()
        return table

    def get_changeable(self, name):
        table = self.get_table(name)
        if not table.can_change:
            raise Http404()
        return table

    def url(self, page, table=None, *query):
        url = reverse(f"admin:judge_databasechange_{page}", args=[table] if table else None)
        return f"{url}?{urlencode(query)}" if query else url

    def row_url(self, table, key, page="row"):
        return self.url(page, table, *(("k", value) for value in key))

    def list_url(self, table, column, value):
        """The rows of a table with this value in a column."""
        return self.url("rows", table, ("f", column), ("o", "is"), ("v", value))

    def make_cell(self, column, text):
        cell = {"text": text, "is_null": text is None, "is_secret": bool(text) and column.is_secret}
        if text is None or cell["is_secret"]:
            return cell
        if len(text) > CELL_TEXT:
            cell["text"] = text[:CELL_TEXT] + "…"
            # Rows of a table come cut from the server already, those of a query do not
            cell["full"] = text[:2000] if len(text) > CELL_TEXT + 1 else ""
        if column.points_to:
            cell["url"] = self.list_url(*column.points_to, text)
        cell["is_number"] = column.is_number and not column.is_yes_no
        return cell

    def admin_url(self, table, key):
        """The page of the same row in the rest of the admin area, which knows more about it."""
        model = table.model
        if model is None or model not in self.admin_site._registry or len(key) != 1:
            return ""
        try:
            return reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_change", args=key)
        except NoReverseMatch:
            return ""

    # ---------- Tables and their rows ----------

    def tables_view(self, request):
        tables = database.list_tables()
        for table in tables:
            table["title"] = table_title(table["model"])
        return self.render(
            request,
            "tables",
            title=_("Database"),
            tables=[table for table in tables if table["rows"]],
            empty_tables=[table for table in tables if not table["rows"]],
            total=len(tables),
            size=sum(table["size"] for table in tables),
        )

    def read_list(self, request, table):
        """What the address of a list asks for: the search, the filters and the order."""
        filters = list(zip(request.GET.getlist("f"), request.GET.getlist("o"), request.GET.getlist("v")))
        filters = [f for f in filters if f[0] in table.by_name and f[1] in database.OPERATORS]
        sort = request.GET.get("sort", "")
        if sort.removeprefix("-") not in table.by_name:
            sort = ""
        return request.GET.get("q", "").strip(), filters, sort

    def rows_view(self, request, name):
        table = self.get_table(name)
        search, filters, sort = self.read_list(request, table)

        def link(search=search, filters=filters, sort=sort, page=None):
            query = [("q", search)] if search else []
            for one in filters:
                query += zip("fov", one)
            query += [("sort", sort)] if sort else []
            return "?" + urlencode(query + ([("p", page)] if page else []))

        where, params = database.make_conditions(table, search, filters)
        problem, rows = "", []
        try:
            paginator = Paginator(range(database.count_rows(table, where, params)), PAGE_ROWS)
            page = paginator.get_page(request.GET.get("p"))
            rows = database.read_rows(
                table,
                where,
                params,
                database.make_order(table, sort),
                max(page.start_index() - 1, 0),
                PAGE_ROWS,
                cut=CELL_TEXT + 1,
            )
        except DatabaseError as error:
            problem, paginator = database.explain(error), Paginator((), PAGE_ROWS)
            page = paginator.get_page(1)

        # Without a choice the rows come in the order of the primary key
        sorted_by = sort or (table.key[0] if table.key else "")
        headers = [
            {
                "column": column,
                "sort": ("descending" if sorted_by.startswith("-") else "ascending")
                if sorted_by.removeprefix("-") == column.name
                else "",
                "url": link(sort=f"-{column.name}" if sorted_by == column.name else column.name),
            }
            for column in table.columns
        ]
        return self.render(
            request,
            "rows",
            title=table.name,
            table=table,
            table_title=table_title(table.model),
            headers=headers,
            rows=[
                {
                    "key": urlencode([("k", value) for value in table.key_of(row)]),
                    "name": ", ".join(table.key_of(row)),
                    "cells": [self.make_cell(c, database.to_text(row[c.name])) for c in table.columns],
                }
                for row in rows
            ],
            problem=problem,
            page=page,
            pages=[
                {"number": n, "url": link(page=n)} if isinstance(n, int) else None
                for n in paginator.get_elided_page_range(page.number, on_each_side=2, on_ends=1)
            ],
            search=search,
            filters=[
                {
                    "text": f"{column} {OPERATOR_NAMES[operator]}"
                    + ("" if operator in database.NO_VALUE else f" “{value}”"),
                    "without": link(filters=filters[:n] + filters[n + 1 :]),
                }
                for n, (column, operator, value) in enumerate(filters)
            ],
            kept=filters,
            sort=sort,
            operators=OPERATOR_NAMES,
            csv_url=self.url("csv", table.name) + link(),
            select=f"SELECT * FROM {table.name} LIMIT 100",
            on_table=True,
        )

    def structure_view(self, request, name):
        table = self.get_table(name)
        return self.render(
            request,
            "structure",
            title=table.name,
            table=table,
            table_title=table_title(table.model),
            columns=[
                {"column": c, "url": self.url("structure", c.points_to[0]) if c.points_to else ""}
                for c in table.columns
            ],
            indexes=database.get_indexes(table),
            pointers=[
                {"table": other, "column": column, "url": self.url("structure", other)}
                for other, column, _own in database.get_pointers(table)
            ],
            statement=database.get_create_statement(table),
            alter=f"ALTER TABLE {table.name} ",
            on_table=True,
        )

    def csv_view(self, request, name):
        table = self.get_table(name)
        search, filters, sort = self.read_list(request, table)
        where, params = database.make_conditions(table, search, filters)
        columns = ", ".join(database.quote(column.name) for column in table.columns)
        sql = f"SELECT {columns} FROM {database.quote(table.name)}{where}{database.make_order(table, sort)}"
        try:
            return self.send_csv(table.name, sql, params)
        except DatabaseError as error:
            messages.error(request, database.explain(error))
            return HttpResponseRedirect(self.url("rows", table.name))

    def send_csv(self, name, sql, params=None):
        rows = database.read_all(sql, params)
        # Reads the names of the columns, so that a query that fails does so before the answer has begun
        first = next(rows)
        writer = csv.writer(Echo())

        def lines():
            yield "\ufeff"  # tells Excel that this is UTF-8
            yield writer.writerow(first)
            for row in rows:
                yield writer.writerow(row)

        response = StreamingHttpResponse(lines(), content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{name}-{timezone.localtime():%Y%m%d-%H%M}.csv"'
        return response

    # ---------- One row ----------

    def make_fields(self, table, row, posted=None):
        """The form. "row" is what is stored, or None for a new row; "posted" is what was typed in and not saved."""
        fields = []
        for column in table.columns:
            stored = database.to_text(row[column.name]) if row else None
            text, is_null = stored, stored is None
            typed = self.read_field(column, posted) if posted is not None else None
            # What the person has not touched is shown as it is now, which may be newer than what they had seen
            if typed and (stored is None or database.digest(typed[0]) != typed[1]):
                text, is_null = typed[0], typed[0] is None
            elif row is None:
                is_null = column.nullable
                text = "0" if column.is_yes_no and not column.nullable else ""
            text = text or ""
            field = {
                "column": column,
                "text": text,
                "is_null": is_null,
                "digest": database.digest(stored),
                "is_read_only": column.is_generated,
                "is_choice": column.is_yes_no and text in ("", "0", "1"),
                "is_long": column.is_long or "\n" in text or "\r" in text,
                "is_secret": column.is_secret,
                "choices": column.choices if len(column.choices) <= 100 else (),
            }
            if stored is not None:
                if column.points_to:
                    field["url"] = self.list_url(*column.points_to, stored)
                    field["url_name"] = f"{column.points_to[0]} {stored}"
                if isinstance(row[column.name], datetime):
                    moment = timezone.localtime(row[column.name].replace(tzinfo=UTC))
                    field["local_time"] = date(moment, "H:i:s d/m/Y")
            fields.append(field)
        return fields

    def read_field(self, column, posted):
        """What was typed in for a column, and the digest of what the page had shown. None if it was not in the form."""
        value, null = f"v-{column.name}", f"n-{column.name}"
        if column.is_generated or (value not in posted and null not in posted):
            return None
        text = None if column.nullable and null in posted else posted.get(value, "")
        return text, posted.get(f"d-{column.name}", "")

    def read_fields(self, table, posted):
        typed = {column.name: self.read_field(column, posted) for column in table.columns}
        return {name: field for name, field in typed.items() if field}

    def add_view(self, request, name):
        table = self.get_changeable(name)
        copied, problem = None, ""
        if request.method == "POST":
            # What is left empty gets the default of the column, if it has one
            values = {
                name: database.plain_newlines(text)
                for name, (text, _shown) in self.read_fields(table, request.POST).items()
                if text or not (table.by_name[name].is_automatic or table.by_name[name].has_default)
            }
            try:
                change = database.add_row(request.user, table, values)
            except (DatabaseError, database.Refused) as error:
                problem = self.explain(error)
            else:
                messages.success(request, _("The row has been added."))
                return HttpResponseRedirect(self.row_url(table.name, change.key))
        elif request.GET.getlist("k"):
            copied = database.get_row(table, request.GET.getlist("k"))
            if copied is None:
                raise Http404()
            for column in table.columns:
                if column.is_automatic or column.is_generated:
                    copied[column.name] = None
        return self.render(
            request,
            "row",
            title=_("Add a row"),
            table=table,
            problem=problem,
            fields=self.make_fields(table, copied, request.POST if request.method == "POST" else None),
            is_new=True,
        )

    def row_view(self, request, name):
        table = self.get_changeable(name)
        key = request.GET.getlist("k")
        problem = ""
        if request.method == "POST":
            typed = self.read_fields(table, request.POST)
            changed = {name: field for name, field in typed.items() if database.digest(field[0]) != field[1]}
            values = {name: text for name, (text, _shown) in changed.items()}
            seen = {name: shown for name, (_text, shown) in changed.items()}
            try:
                change = database.change_row(request.user, table, key, values, seen)
            except (DatabaseError, database.Refused) as error:
                problem = self.explain(error)
            else:
                if change is None:
                    messages.info(request, _("Nothing was different, so nothing was saved."))
                else:
                    key = change.key
                    messages.success(request, _("Saved: %s.") % ", ".join(change.after))
                return HttpResponseRedirect(self.row_url(table.name, key))
        row = database.get_row(table, key)
        if row is None:
            messages.warning(request, _("There is no such row in %s any more.") % table.name)
            return HttpResponseRedirect(self.url("rows", table.name))
        return self.render(
            request,
            "row",
            title=f"{table.name} {', '.join(key)}",
            table=table,
            problem=problem,
            fields=self.make_fields(table, row, request.POST if request.method == "POST" else None),
            pointing=self.get_pointing(table, [row]),
            admin_url=self.admin_url(table, key),
            copy_url=self.row_url(table.name, key, "add"),
            delete_url=self.row_url(table.name, key, "delete"),
        )

    def get_pointing(self, table, rows):
        pointing = database.count_pointing_rows(table, rows)
        targets = {(other, column): own for other, column, own in database.get_pointers(table)}
        for item in pointing:
            if len(rows) == 1:
                value = database.to_text(rows[0][targets[item["table"], item["column"]]])
                item["url"] = self.list_url(item["table"], item["column"], value)
        return pointing

    def explain(self, error):
        return database.explain(error) if isinstance(error, DatabaseError) else str(error)

    def delete_view(self, request, name):
        """Asks first. The rows come from the ticks of the list, each as the query of its own page, or from ?k=."""
        table = self.get_changeable(name)
        chosen = request.POST.getlist("row") or ([request.GET.urlencode()] if "k" in request.GET else [])
        if not chosen or len(chosen) > MAX_KEYS:
            return HttpResponseRedirect(self.url("rows", table.name))
        rows = []
        for query in chosen:
            row = database.get_row(table, QueryDict(query).getlist("k"))
            if row is not None:
                rows.append(row)
        problem = ""
        if request.method == "POST" and "_delete" in request.POST:
            try:
                count = len(database.delete_rows(request.user, table, [table.key_of(row) for row in rows]))
            except DatabaseError as error:
                problem = self.explain(error)
            else:
                text = ngettext("%d row has been deleted.", "%d rows have been deleted.", count) % count
                messages.success(request, f"{text} {_('You can put them back on the page of changes.')}")
                return HttpResponseRedirect(self.url("rows", table.name))
        return self.render(
            request,
            "delete",
            title=_("Delete rows"),
            table=table,
            problem=problem,
            chosen=chosen,
            rows=[
                {
                    "url": self.row_url(table.name, table.key_of(row)),
                    "name": ", ".join(table.key_of(row)),
                    "cells": [
                        (column.name, self.make_cell(column, database.to_text(row[column.name])))
                        for column in table.columns
                        if column.name not in table.key and not column.is_secret
                    ][:4],
                }
                for row in rows
            ],
            pointing=self.get_pointing(table, rows),
            admin_url=self.admin_url(table, table.key_of(rows[0])) if len(rows) == 1 else "",
        )

    # ---------- SQL ----------

    def sql_view(self, request):
        sql = (request.POST if request.method == "POST" else request.GET).get("sql", "")
        result, problem, columns = None, "", []
        if request.method == "POST" and sql.strip():
            try:
                if "_csv" in request.POST and database.kind_of(sql) == database.READ:
                    return self.send_csv("sql", sql)
                result, change = self.run_sql(request, sql)
                if change and not result.columns:
                    messages.success(request, _("The statement has been run."))
                    return HttpResponseRedirect(self.url("change", change.pk))
            except DatabaseError as error:
                problem = database.explain(error)
        if result is not None:
            columns = [database.Column(name, "", "", True, "", "", 0) for name in result.columns]
        dump = newest_dump()
        return self.render(
            request,
            "sql",
            title="SQL",
            sql=sql,
            result=result,
            problem=problem,
            rows=[[self.make_cell(c, text) for c, text in zip(columns, row)] for row in result.rows] if result else [],
            dumped_on=datetime.fromtimestamp(dump.stat().st_mtime, UTC) if dump else None,
            seconds=database.SECONDS,
        )

    def run_sql(self, request, sql):
        agreed = request.POST.get("_agreed")
        if agreed is None:
            return database.run_sql(sql), None
        # Logged before it runs: afterwards could be too late
        change = DatabaseChange.objects.create(user=request.user, action=DatabaseChange.SQL, statement=sql)
        try:
            result = database.run_sql(sql, save=True, expect=int(agreed) if agreed.isdigit() else None)
        except DatabaseError:
            change.delete()
            raise
        if not result.saved:
            change.delete()
            return result, None
        DatabaseChange.objects.filter(pk=change.pk).update(row_count=result.row_count)
        return result, change

    # ---------- The log ----------

    def log_view(self, request):
        paginator = Paginator(DatabaseChange.objects.select_related("user"), PAGE_ROWS)
        page = paginator.get_page(request.GET.get("p"))
        return self.render(
            request,
            "log",
            title=_("Changes made here"),
            page=page,
            pages=[
                {"number": n, "url": f"?p={n}"} if isinstance(n, int) else None
                for n in paginator.get_elided_page_range(page.number, on_each_side=2, on_ends=1)
            ],
        )

    def change_view(self, request, pk):
        change = get_object_or_404(DatabaseChange.objects.select_related("user"), pk=pk)
        before, after = change.before or {}, change.after or {}

        def cell(name, values):
            text = values.get(name)
            is_secret = bool(text) and bool(database.SECRET.search(name))
            return {"is_null": text is None, "is_secret": is_secret, "text": text}

        return self.render(
            request,
            "change",
            title=str(change),
            change=change,
            columns=[
                {"name": name, "before": cell(name, before), "after": cell(name, after)} for name in {**before, **after}
            ],
            row_url=self.row_url(change.table, change.key) if change.table and change.action != "D" else "",
        )

    @method_decorator(require_POST)
    def undo_view(self, request, pk):
        change = get_object_or_404(DatabaseChange, pk=pk)
        try:
            result = database.undo(request.user, change)
        except (DatabaseError, database.Refused) as error:
            messages.error(request, self.explain(error))
            return HttpResponseRedirect(self.url("change", pk))
        messages.success(request, _("The old values are back."))
        if result is None or result.action == DatabaseChange.DELETED:
            return HttpResponseRedirect(self.url("rows", change.table))
        return HttpResponseRedirect(self.row_url(result.table, result.key))
