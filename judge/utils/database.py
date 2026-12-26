"""
What the database pages of the admin area do with the tables: read, change and undo rows, and run SQL.

Table and column names only ever come from the server's own lists (get_table), values are always passed as parameters.
Values are shown, typed in and logged as text, with None for NULL.
"""

import hashlib
import re
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from functools import cached_property
from time import perf_counter

from django.apps import apps
from django.core.cache import cache
from django.db import connection, connections, transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from judge.models import DatabaseChange

SECONDS = 30  # a statement may take
RESULT_ROWS = 500  # that the page shows of a query
EXACT_COUNT = 200_000  # rows, above it the list of tables shows the server's estimate

SECRET = re.compile(
    r"password|secret|token|auth_key|activation_key|session_(key|data)|extra_data|totp_key|scratch_codes"
)
READS = {"SELECT", "SHOW", "DESCRIBE", "DESC", "EXPLAIN", "WITH", "VALUES"}
CHANGES = {"INSERT", "UPDATE", "DELETE", "REPLACE"}
READ, CHANGE, OTHER = "read", "change", "other"

# Only the logout list of the API and the counts of wrong passwords and codes have to survive: nothing else in the
# cache guards anything.
KEEP_CACHED = (b":blacklist:", b":database:", b":login:", b":two-factor:")


class Refused(Exception):
    """Nothing was changed, and the text tells the person why."""


def quote(name):
    # Every query with a name in it also has parameters, so that a % has to be doubled.
    return "`%s`" % name.replace("`", "``").replace("%", "%%")


def to_text(value):
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, bytes):
        return "0x" + value.hex()
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, float):
        return repr(value)
    return str(value)


def plain_newlines(text):
    return text and text.replace("\r\n", "\n").replace("\r", "\n")


def digest(text):
    """
    Stands for the value that a page showed. Every kind of line break counts as the same, because browsers send them
    all back as one kind.
    """
    return "" if text is None else hashlib.sha256(plain_newlines(text).encode("utf-8", "replace")).hexdigest()[:20]


# ---------- What there is ----------


@dataclass
class Column:
    name: str
    type: str  # int
    full_type: str  # int(11) unsigned
    nullable: bool
    default: str
    extra: str
    length: int
    points_to: tuple = None  # the table and the column of a foreign key
    field: object = None  # the field of the Django model, if there is one

    @property
    def is_text(self):
        return "char" in self.type or "text" in self.type or self.type in ("enum", "set", "json")

    @property
    def is_long(self):
        return "text" in self.type or self.type == "json" or (self.length or 0) > 255

    @property
    def is_binary(self):
        return "blob" in self.type or "binary" in self.type or self.type in ("bit", "geometry")

    @property
    def is_number(self):
        return "int" in self.type or self.type in ("double", "float", "decimal")

    @property
    def is_yes_no(self):
        return self.full_type == "tinyint(1)"

    @property
    def is_time(self):
        return self.type in ("datetime", "timestamp")

    @property
    def is_secret(self):
        return bool(SECRET.search(self.name))

    @property
    def is_automatic(self):
        return "auto_increment" in self.extra

    @property
    def has_default(self):
        return self.default not in (None, "NULL")  # MariaDB writes the word

    @property
    def is_generated(self):
        return "GENERATED" in self.extra.upper() and "DEFAULT_GENERATED" not in self.extra.upper()

    @property
    def label(self):
        """What Django calls it, unless that is only the name of the column again."""
        name = str(getattr(self.field, "verbose_name", ""))
        same = name.lower().replace(" ", "_") in (self.name.lower(), self.name.lower().removesuffix("_id"))
        return "" if same else name

    @property
    def choices(self):
        return [(to_text(value), str(text)) for value, text in getattr(self.field, "flatchoices", ())]


@dataclass
class Table:
    name: str
    columns: list
    key: list = field(default_factory=list)  # the names of the columns of the primary key
    is_view: bool = False

    @cached_property
    def by_name(self):
        return {column.name: column for column in self.columns}

    @property
    def can_change(self):
        return bool(self.key) and not self.is_view

    @property
    def model(self):
        return get_models().get(self.name)

    def key_of(self, row):
        return [to_text(row[name]) for name in self.key]


def get_models():
    """The Django model behind each table, those between two models included."""
    models = {}
    for model in apps.get_models(include_auto_created=True):
        if not model._meta.proxy:
            models.setdefault(model._meta.db_table, model)
    return models


def _fetch(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, list(params))
        return cursor.fetchall()


def _fetch_dicts(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, list(params))
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]


def _count_all(parts):
    """Runs many "SELECT COUNT(*)" as one query. Takes and returns a dictionary."""
    if not parts:
        return {}
    names, queries = zip(*parts.items())
    sql = " UNION ALL ".join(f"SELECT {n} AS n, ({query}) AS c" for n, (query, _params) in enumerate(queries))
    rows = _fetch(sql, [param for _query, params in queries for param in params])
    return {names[int(n)]: count for n, count in rows}


def list_tables():
    rows = _fetch(
        "SELECT table_name, table_type, table_rows, data_length + index_length FROM information_schema.tables "
        "WHERE table_schema = DATABASE() ORDER BY table_name"
    )
    models = get_models()
    tables = [
        {
            "name": name,
            "is_view": kind != "BASE TABLE",
            "rows": estimate or 0,
            "is_estimate": (estimate or 0) > EXACT_COUNT,
            "size": size or 0,
            "model": models.get(name),
        }
        for name, kind, estimate, size in rows
    ]
    # The server only guesses the number of rows, and for small tables badly
    small = {t["name"]: (f"SELECT COUNT(*) FROM {quote(t['name'])}", ()) for t in tables if not t["is_estimate"]}
    counts = _count_all(small)
    for table in tables:
        table["rows"] = counts.get(table["name"], table["rows"])
    return tables


def get_table(name):
    """Everything about one table, or None. The name may come from the address of the page."""
    kind = _fetch(
        "SELECT table_name, table_type FROM information_schema.tables "
        "WHERE table_schema = DATABASE() AND table_name = %s",
        [name],
    )
    if not kind or kind[0][0] != name:
        return None
    model = get_models().get(name)
    fields = {field.column: field for field in model._meta.local_fields} if model else {}
    columns = [
        Column(
            name=row[0],
            type=row[1].lower(),
            full_type=to_text(row[2]),
            nullable=row[3] == "YES",
            default=to_text(row[4]),
            extra=row[5] or "",
            length=row[6],
            field=fields.get(row[0]),
        )
        for row in _fetch(
            "SELECT column_name, data_type, column_type, is_nullable, column_default, extra, character_maximum_length "
            "FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = %s "
            "ORDER BY ordinal_position",
            [name],
        )
    ]
    table = Table(name=name, columns=columns, is_view=kind[0][1] != "BASE TABLE")
    for constraint, column, other_table, other_column in _fetch(
        "SELECT constraint_name, column_name, referenced_table_name, referenced_column_name "
        "FROM information_schema.key_column_usage WHERE table_schema = DATABASE() AND table_name = %s "
        "ORDER BY ordinal_position",
        [name],
    ):
        if constraint == "PRIMARY":
            table.key.append(column)
        elif other_table:
            table.by_name[column].points_to = (other_table, other_column)
    return table


def get_indexes(table):
    indexes = {}
    for name, column, not_unique in _fetch(
        "SELECT index_name, column_name, non_unique FROM information_schema.statistics "
        "WHERE table_schema = DATABASE() AND table_name = %s "
        "ORDER BY index_name <> 'PRIMARY', index_name, seq_in_index",
        [table.name],
    ):
        index = indexes.setdefault(name, {"name": name, "columns": [], "unique": not int(not_unique)})
        index["columns"].append(column)
    return list(indexes.values())


def get_create_statement(table):
    return _fetch(f"SHOW CREATE {'VIEW' if table.is_view else 'TABLE'} {quote(table.name)}")[0][1]


def get_pointers(table):
    """The foreign keys of all tables that point to this one: table, column and the column they point to."""
    return _fetch(
        "SELECT table_name, column_name, referenced_column_name FROM information_schema.key_column_usage "
        "WHERE table_schema = DATABASE() AND referenced_table_schema = DATABASE() AND referenced_table_name = %s "
        "ORDER BY table_name, column_name",
        [table.name],
    )


def count_pointing_rows(table, rows):
    """How many rows elsewhere belong to these. The server does not delete a row as long as there are any."""
    parts = {}
    for other, column, own_column in get_pointers(table):
        values = [row[own_column] for row in rows if row[own_column] is not None]
        if values:
            marks = ", ".join(["%s"] * len(values))
            parts[other, column] = (
                f"SELECT COUNT(*) FROM {quote(other)} WHERE {quote(column)} IN ({marks})",
                values,
            )
    return [
        {"table": other, "column": column, "count": count}
        for (other, column), count in _count_all(parts).items()
        if count
    ]


# ---------- Reading rows ----------

OPERATORS = {
    "is": "{} = %s",
    "has": "{} LIKE %s",
    "not": "NOT ({} <=> %s)",
    "gt": "{} > %s",
    "lt": "{} < %s",
    "null": "{} IS NULL",
    "set": "{} IS NOT NULL",
}
NO_VALUE = ("null", "set")


def _like(text):
    return f"%{connection.ops.prep_for_like_query(text)}%"


def make_conditions(table, search="", filters=()):
    """The WHERE of a list. Each filter is a column, one of OPERATORS and a value; unknown ones are left out."""
    conditions, params = [], []
    for name, operator, value in filters:
        if name in table.by_name and operator in OPERATORS:
            conditions.append(OPERATORS[operator].format(quote(name)))
            if operator not in NO_VALUE:
                params.append(_like(value) if operator == "has" else value)
    if search:
        matches = []
        for column in table.columns:
            if column.is_text and not column.is_secret:
                matches.append(f"{quote(column.name)} LIKE %s")
                params.append(_like(search))
            elif column.is_number and re.fullmatch(r"-?\d{1,18}(\.\d+)?", search):
                matches.append(f"{quote(column.name)} = %s")
                params.append(search)
        conditions.append(f"({' OR '.join(matches) or 'FALSE'})")
    return (f" WHERE {' AND '.join(conditions)}" if conditions else ""), params


def make_order(table, sort=""):
    name = sort.removeprefix("-")
    order = [f"{quote(name)}{' DESC' if sort.startswith('-') else ''}"] if name in table.by_name else []
    order += [quote(key) for key in table.key if key != name]
    return f" ORDER BY {', '.join(order)}" if order else ""


def count_rows(table, where="", params=()):
    return _fetch(f"SELECT COUNT(*) FROM {quote(table.name)}{where}", params)[0][0]


def read_rows(table, where, params, order, start, size, cut=0):
    """Some rows of a list. Long texts are cut by the server already: a page of statements would be megabytes."""
    columns = ", ".join(
        f"LEFT({quote(c.name)}, {int(cut)}) AS {quote(c.name)}" if cut and c.is_long and c.is_text else quote(c.name)
        for c in table.columns
    )
    return _fetch_dicts(
        f"SELECT {columns} FROM {quote(table.name)}{where}{order} LIMIT %s OFFSET %s", [*params, size, start]
    )


def _where_key(table, key):
    if len(key) != len(table.key) or not key:
        return None
    # Compared as text too, or MySQL would take "5abc" for 5 and open the wrong row
    conditions = [f"{quote(name)} = %s AND CAST({quote(name)} AS CHAR) = %s" for name in table.key]
    return " WHERE " + " AND ".join(conditions), [value for value in key for _twice in range(2)]


def get_row(table, key, lock=False):
    where = _where_key(table, key)
    if where is None:
        return None
    rows = _fetch_dicts(f"SELECT * FROM {quote(table.name)}{where[0]}{' FOR UPDATE' if lock else ''}", where[1])
    return rows[0] if len(rows) == 1 else None


# ---------- Changing rows ----------


def _to_value(column, text):
    if column.is_binary and text is not None:
        try:
            return bytes.fromhex(text.removeprefix("0x"))
        except ValueError:
            raise Refused(
                _("%(column)s holds bytes: write them as 0x and hexadecimal digits.") % {"column": column.name}
            )
    return text


def _typed_over(old, text):
    """
    What somebody typed in a browser, which sends every line break as CR LF. The rows of the site have both kinds, so
    the kind stays as it was.
    """
    return text if text is None or "\r\n" in (old or "") else plain_newlines(text)


def _texts(row, names=None):
    return {name: to_text(value) for name, value in row.items() if names is None or name in names}


def _log(user, action, table, key, before=None, after=None):
    return DatabaseChange.objects.create(
        user=user, action=action, table=table.name, key=key, before=before, after=after, row_count=1
    )


def _insert(table, values):
    names = list(values)
    marks = ", ".join(["%s"] * len(names))
    with connection.cursor() as cursor:
        cursor.execute(
            f"INSERT INTO {quote(table.name)} ({', '.join(map(quote, names))}) VALUES ({marks})",
            [_to_value(table.by_name[name], values[name]) for name in names],
        )
        new_id = cursor.lastrowid
    return [str(new_id) if values.get(name) is None else values[name] for name in table.key]


def _update(table, key, values):
    where, params = _where_key(table, key)
    sets = ", ".join(f"{quote(name)} = %s" for name in values)
    with connection.cursor() as cursor:
        cursor.execute(
            f"UPDATE {quote(table.name)} SET {sets}{where}",
            [*(_to_value(table.by_name[name], text) for name, text in values.items()), *params],
        )
    return [values.get(name, old) for name, old in zip(table.key, key)]


def _find_again(table, key):
    """The row as the server stored it, which can differ from what was typed: 01 becomes 1."""
    row = get_row(table, key)
    if row is None:
        where = " WHERE " + " AND ".join(f"{quote(name)} = %s" for name in table.key)
        rows = _fetch_dicts(f"SELECT * FROM {quote(table.name)}{where}", key)
        if len(rows) != 1:
            raise Refused(_("The server did not store the row as it was typed in. Nothing was changed."))
        row = rows[0]
    return row


def add_row(user, table, values):
    with transaction.atomic():
        row = _find_again(table, _insert(table, values))
        change = _log(user, DatabaseChange.ADDED, table, table.key_of(row), after=_texts(row))
        transaction.on_commit(forget_cached)
    return change


def change_row(user, table, key, values, seen=None):
    """
    Writes only the given columns. "seen" is for values out of a form and holds the digests of what they were when the
    person opened the page; if somebody else has changed one of them since, nothing is written. Returns None if nothing
    is different.
    """
    with transaction.atomic():
        row = get_row(table, key, lock=True)
        if row is None:
            raise Refused(_("This row is not there any more."))
        old = _texts(row, values)
        for name, shown in (seen or {}).items():
            if digest(old[name]) != shown:
                raise Refused(
                    _("%(column)s has been changed by somebody else in the meantime. Nothing was saved.")
                    % {"column": name}
                )
        if seen is not None:
            values = {name: _typed_over(old[name], text) for name, text in values.items()}
        values = {name: text for name, text in values.items() if text != old[name]}
        if not values:
            return None
        row = _find_again(table, _update(table, key, values))
        new = _texts(row, values)
        different = [name for name in new if new[name] != old[name]]
        if not different:
            return None
        change = _log(
            user,
            DatabaseChange.CHANGED,
            table,
            table.key_of(row),
            before={name: old[name] for name in different},
            after={name: new[name] for name in different},
        )
        transaction.on_commit(forget_cached)
    return change


def delete_rows(user, table, keys):
    changes = []
    with transaction.atomic():
        for key in keys:
            row = get_row(table, key, lock=True)
            if row is None:
                continue
            where, params = _where_key(table, key)
            with connection.cursor() as cursor:
                cursor.execute(f"DELETE FROM {quote(table.name)}{where}", params)
            changes.append(_log(user, DatabaseChange.DELETED, table, key, before=_texts(row)))
        transaction.on_commit(forget_cached)
    return changes


def undo(user, change):
    """Puts the old values back, as long as nobody has changed them since. This is a change like any other."""
    with transaction.atomic():
        change = DatabaseChange.objects.select_for_update().get(pk=change.pk)
        if not change.can_be_undone:
            raise Refused(_("This has been undone already, or it cannot be undone."))
        table = get_table(change.table)
        columns = {*(change.before or {}), *(change.after or {})}
        if table is None or not table.can_change or not columns <= set(table.by_name):
            raise Refused(_("The table does not have the same columns any more."))
        if change.action == DatabaseChange.DELETED:
            stored = {name: text for name, text in change.before.items() if not table.by_name[name].is_generated}
            result = add_row(user, table, stored)
        else:
            row = get_row(table, change.key, lock=True)
            if row is None:
                raise Refused(_("This row is not there any more."))
            if _texts(row, change.after) != change.after:
                raise Refused(_("The row has been changed again since. Open it to see what it is now."))
            if change.action == DatabaseChange.ADDED:
                result = delete_rows(user, table, [change.key])[0]
            else:
                result = change_row(user, table, change.key, change.before)
        change.undone_on = timezone.now()
        change.save(update_fields=["undone_on"])
    return result


def forget_cached():
    """
    The site keeps lists, counts and pages for up to a day and learns of changes through Django's signals. There are
    none for what is written here, so everything is read again.
    """
    backend = getattr(cache, "_cache", None)
    if not hasattr(backend, "get_client"):
        cache.clear()
        return
    client = backend.get_client(write=True)
    keys = [
        key for key in client.scan_iter(match=cache.make_key("*"), count=1000) if not any(k in key for k in KEEP_CACHED)
    ]
    if keys:
        client.delete(*keys)


# ---------- SQL ----------


@dataclass
class Result:
    kind: str
    columns: list = field(default_factory=list)
    rows: list = field(default_factory=list)
    has_more: bool = False
    row_count: int = None
    seconds: float = 0
    saved: bool = False


def kind_of(sql):
    """
    What a statement may do, by its first word. What is not known counts as OTHER, which nothing can take back. The
    server gets a single statement at a time, so that a harmless first word cannot hide a second one.
    """
    rest = sql
    while True:
        # "/*!" and "/*M!" are not comments: the server runs what is in them
        match = re.match(r"[\s(]+|--(\s[^\n]*)?(\n|$)|#[^\n]*(\n|$)|/\*(?!M?!).*?\*/", rest, re.DOTALL)
        if not match:
            break
        rest = rest[match.end() :]
    word = re.match(r"[A-Za-z]*", rest)[0].upper()
    return READ if word in READS else CHANGE if word in CHANGES else OTHER


@contextmanager
def _own_connection():
    """
    A connection of its own for a statement that was typed in: whatever it sets, locks or breaks ends with it, and it
    never runs more than one statement.
    """
    own = connections["default"].copy()
    # Without local_infile, LOAD DATA cannot read the files of this server
    own.settings_dict["OPTIONS"].update(multi_statements=False, local_infile=0)
    try:
        own.connect()
        if own.mysql_is_mariadb:
            with own.cursor() as cursor:
                cursor.execute("SET max_statement_time = %s", [SECONDS])
        yield own
    finally:
        own.close()


def _execute(own, sql, params=None):
    # Not at the top: translations are compiled on machines without the MySQL library
    from MySQLdb.cursors import SSCursor

    # Reads the rows from the server one by one instead of keeping all of them in memory
    cursor = own.connection.cursor(SSCursor)
    cursor.execute(sql, params)
    return cursor


def _names(cursor):
    return [column[0] for column in cursor.description or ()]


def run_sql(sql, save=False, expect=None):
    """
    Runs one statement. Without "save", a change is taken back at once and only its number of rows is returned, and a
    statement that cannot be taken back is not run at all. "expect" is the number of rows that the person agreed to:
    if it is another one now, nothing is saved either.
    """
    sql = sql.strip().rstrip(";").rstrip()
    kind = kind_of(sql)
    result = Result(kind)
    if kind == OTHER and not save:
        return result
    with _own_connection() as own, own.wrap_database_errors:
        if kind == READ:
            own.connection.query("START TRANSACTION READ ONLY")
        elif kind == CHANGE:
            own.connection.query("START TRANSACTION")
        start = perf_counter()
        cursor = _execute(own, sql)
        result.columns = _names(cursor)
        if result.columns:
            rows = cursor.fetchmany(RESULT_ROWS + 1)
            result.has_more = len(rows) > RESULT_ROWS
            result.rows = [[to_text(value) for value in row] for row in rows[:RESULT_ROWS]]
            if kind == CHANGE:  # RETURNING
                result.row_count = len(rows) + len(cursor.fetchall())
        else:
            result.row_count = cursor.rowcount
        result.seconds = perf_counter() - start
        if kind == CHANGE:
            result.saved = save and (expect is None or expect == result.row_count)
            own.connection.query("COMMIT" if result.saved else "ROLLBACK")
        elif kind == OTHER:
            result.saved = True
    if result.saved:
        forget_cached()
    return result


def read_all(sql, params=None):
    """The column names and then every row of a query, for a file. Reads while the file is being sent."""
    if kind_of(sql) != READ:
        raise ValueError("Only for queries that read")
    with _own_connection() as own, own.wrap_database_errors:
        own.connection.query("START TRANSACTION READ ONLY")
        cursor = _execute(own, sql.strip().rstrip(";"), params)
        yield _names(cursor)
        for row in cursor:
            yield [to_text(value) for value in row]


# ---------- What went wrong ----------


def explain(error):
    """An error of the server as a sentence for the person, with the server's own words behind it."""
    code, message = (*error.args, "", "")[:2] if error.args else ("", "")
    sentences = {
        1048: _("A column without NULL needs a value."),
        1062: _("Another row already has this value, and it may only exist once."),
        1064: _("This is not valid SQL. Only one statement can run at a time."),
        1142: _("The site's database account may not do this."),
        1146: _("There is no such table."),
        1054: _("There is no such column."),
        1217: _("Other rows still belong to this one."),
        1264: _("The number is too large or too small for this column."),
        1292: _("The value has the wrong form for this column."),
        1364: _("A column without a default needs a value."),
        1366: _("The value has the wrong form for this column."),
        1406: _("The text is too long for this column."),
        1451: _("Other rows still belong to this one."),
        1452: _("The row that this one should belong to does not exist."),
        1792: _("This would change something, so it does not run as a query."),
        1969: _("The statement took longer than %d seconds and was stopped.") % SECONDS,
    }
    sentence = sentences.get(code)
    raw = f"{message} ({code})" if message else str(error)
    return f"{sentence} {raw}" if sentence else raw
