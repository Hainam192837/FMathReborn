"""What the fmath-* commands share: where the site is, how to close it and how to dump its database."""

import contextlib
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

APP = Path("/home/ubuntu/FMath")
WWW = Path("/var/www/fmath")
OWNER = "ubuntu"
UNITS = ["fmath-web", "fmath-ws", "fmath-celery", "fmath-bridge"]
SITE = Path("/etc/nginx/sites-available/fmath")
DUMPS = APP.with_name("fmath-db")
COPIES = WWW / "ban-sao"  # with files of the whole site for the super admin, see judge/site_copy.py
RUN = Path("/run/fmath-clone")

PAGE = WWW / "bao-tri.html"
CLOSED = Path("/etc/nginx/fmath-clone-bao-tri.conf")
MYSELF, VISITOR = "127.0.0.1", "127.0.0.2"  # addresses to ask the site from: RULES only let the first one in

# CLOSED is part of the site's nginx configuration for as long as it exists. The site is stopped then,
# so nginx answers everybody with the finished PAGE. What stays reachable: the files which that page
# needs, the address that fmath-clone sends the data from and the checks for the certificate. This
# machine itself still gets the real site, to see that it works before visitors come back.
RULES = f"""# Khi có file này, khách chỉ thấy trang "FMath đang bảo trì". Mở lại site: sudo fmath-bao-tri tat
set $closed 1;
if ($uri ~ "^/(static|clone|\\.well-known)/|^/bao-tri\\.html$") {{ set $closed 0; }}
if ($remote_addr = {MYSELF}) {{ set $closed 0; }}
if ($closed) {{ return 503; }}
error_page 503 /{PAGE.name};
location = /{PAGE.name} {{
    internal;
    root {WWW};
    add_header Retry-After 120 always;
    add_header Cache-Control no-store always;
}}
"""

RENDER = """
import django

django.setup()

from django.conf import settings
from django.template.loader import render_to_string

from judge.themes import get_active_theme

print(render_to_string("maintenance.html", {"theme": get_active_theme(), "version": settings.STATIC_VERSION}))
"""

# For when the site cannot even render a page any more.
PLAIN_PAGE = """<!DOCTYPE html>
<html lang="vi">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="30">
<title>FMath đang bảo trì</title>
<body style="font: 1.1rem/1.6 system-ui, sans-serif; margin: 15vh auto; max-width: 34rem; padding: 0 1.25rem">
<h1>FMath đang bảo trì</h1>
<p>Site tạm đóng để bảo trì máy chủ. Tài khoản, bài đã nộp và điểm của bạn vẫn còn nguyên.
Trang này tự mở lại khi xong.</p>
"""


class Failure(Exception):
    pass


def say(text=""):
    # The terminal can be gone while a command is still running.
    with contextlib.suppress(OSError):
        print(text, flush=True)


def run(*command, **options):
    """Run a command and return what it printed."""
    done = subprocess.run([str(word) for word in command], capture_output=True, text=True, **options)
    if done.returncode:
        raise Failure(f"{command[0]}: {done.stderr.strip() or done.returncode}")
    return done.stdout


def sql(query):
    return run("mysql", "--batch", "--raw", "--skip-column-names", "-e", query)


def in_site(*arguments):
    """Run the site's own Python as the user it belongs to. Only the last line of an error is of use here."""
    command = ["runuser", "-u", OWNER, "--", APP / ".venv/bin/python", *arguments]
    try:
        return run(*command, cwd=APP, env={**os.environ, "DJANGO_SETTINGS_MODULE": "tmath.settings"})
    except Failure as failure:
        raise Failure(str(failure).splitlines()[-1]) from None


def database():
    """Name and user of the site's database, and the server and port it sends mail through."""
    code = (
        "import json; from django.conf import settings as s; d = s.DATABASES['default'];"
        "print(json.dumps([d['NAME'], d['USER'], s.EMAIL_HOST, s.EMAIL_PORT]))"
    )
    return json.loads(in_site("-c", code))


def domain():
    return re.search(r"^\s*server_name\s+([^\s;]+)", SITE.read_text(), re.M)[1]


def counts(name):
    """How many members, problems and submissions the database has."""
    query = "select (select count(*) from `{0}`.auth_user), (select count(*) from `{0}`.judge_problem),"
    query += " (select count(*) from `{0}`.judge_submission)"
    return sql(query.format(name)).split()


def in_words(numbers):
    return "{} thành viên, {} bài tập, {} bài nộp".format(*numbers)


def contests_now(name):
    query = f"select name from `{name}`.judge_contest"
    return sql(f"{query} where start_time <= utc_timestamp() and end_time > utc_timestamp()").splitlines()


# ---- closing and opening the site


def is_closed():
    return CLOSED.exists()


def answers(status, asker, patience):
    """Wait until the site answers with this status. False if it does not."""
    name = domain()
    ask = ["curl", "-s", "-o", "/dev/null", "-m", "10", "-w", "%{http_code}", "--interface", asker]
    ask += ["--resolve", f"{name}:443:127.0.0.1", f"https://{name}/"]
    until = time.time() + patience
    while subprocess.run(ask, capture_output=True, text=True).stdout != status:
        if time.time() > until:
            return False
        time.sleep(0.3)
    return True


def close_site(name, report=say):
    """Show visitors the maintenance page, let the judge finish its work and stop the site."""
    try:
        page = in_site("-c", RENDER)
    except Failure as failure:
        report(f"Lưu ý: không dựng được trang bảo trì theo theme của site nên dùng trang đơn giản ({failure})")
        page = PLAIN_PAGE
    PAGE.write_text(page)
    PAGE.chmod(0o644)
    CLOSED.write_text(RULES)
    try:
        run("nginx", "-t")
        run("systemctl", "reload", "nginx")
    except Failure:
        CLOSED.unlink()
        raise
    answers("503", VISITOR, 10)  # nginx takes a moment to follow, and nobody may submit after the queue was looked at
    report('Đã đóng site, khách thấy trang "FMath đang bảo trì"')
    wait_for_judge(name, report)
    # The bridge stays: nobody can reach it from outside, and a judge that lost it only looks once a minute
    # whether it is back.
    run("systemctl", "stop", *(unit for unit in UNITS if unit != "fmath-bridge"))


def wait_for_judge(name, report):
    """Whenever a bridge starts, it gives up on all submissions without a result: let the judge finish them."""
    if subprocess.run(["systemctl", "is-active", "--quiet", "fmath-bridge"]).returncode:
        return  # stopped already, so nothing is being judged
    query = "select (select count(*) from `{0}`.judge_submission where status in ('QU', 'P', 'G')),"
    query += " (select count(*) from `{0}`.judge_judge where online)"
    time.sleep(1)  # for a submission that was on its way when the page went up
    before = None
    while True:
        try:
            left, judges = now = sql(query.format(name)).split()
        except Failure:  # a broken database is no reason to stay open
            return
        if left == "0":
            return
        if before is None:
            report(f"Chờ máy chấm chấm nốt {left} bài")
        if now != before:
            before = now
            until = time.time() + (30 if judges == "0" else 120)  # a judge that is not there may be about to connect
        if time.time() > until:
            break
        time.sleep(1)
    report(f"Lưu ý: {left} bài chưa chấm xong. Sau này bài nào thành lỗi hệ thống thì chấm lại ở trang quản trị")


def open_site():
    """Start the site, and let visitors in once it answers."""
    run("systemctl", "start", *UNITS)
    if not answers("200", MYSELF, 90):
        raise Failure("site không trả lời nên vẫn để trang bảo trì. Xem: sudo journalctl -u fmath-web -n 50")
    CLOSED.unlink(missing_ok=True)
    run("systemctl", "reload", "nginx")
    answers("200", VISITOR, 10)


# ---- dumping the database


def has_database(name):
    return bool(sql(f"select 1 from information_schema.schemata where schema_name = '{name}'").strip())


def empty_database(name):
    """The statements that leave the database there, but empty."""
    create = f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"
    if has_database(name):
        create = sql(f"show create database `{name}`").strip().split("\t")[1]
    # the tables refer to each other, which would keep some of them from being dropped
    return f"SET foreign_key_checks = 0; {create.replace('CREATE DATABASE', 'CREATE OR REPLACE DATABASE', 1)};\n"


def dump_database(name, label=""):
    """Write the whole database to a new file in DUMPS, which only root and OWNER can read."""
    DUMPS.mkdir(mode=0o700, exist_ok=True)
    shutil.chown(DUMPS, OWNER, OWNER)
    path = DUMPS / f"fmath-{time.strftime('%Y%m%d-%H%M%S')}{label}.sql.gz"
    unfinished = path.with_name(f"{path.name}.dang-ghi")
    command = ["nice", "-n", "10", "mysqldump", "--single-transaction", "--routines", "--triggers", "--events"]
    command += ["--default-character-set=utf8mb4", name]
    try:
        with open(os.open(unfinished, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as file:
            with tempfile.TemporaryFile() as errors:
                dump = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=errors)
                pack = subprocess.run(["gzip", "-c"], stdin=dump.stdout, stdout=file, stderr=errors)
                dump.stdout.close()
                if dump.wait() or pack.returncode:
                    errors.seek(0)
                    raise Failure(f"không dump được database: {errors.read()[-300:].decode(errors='replace').strip()}")
        shutil.chown(unfinished, OWNER, OWNER)
        unfinished.rename(path)
    finally:
        unfinished.unlink(missing_ok=True)
    return path


def size(path):
    kilobytes = path.stat().st_size / 1000
    return f"{kilobytes:.0f} KB" if kilobytes < 1000 else f"{kilobytes / 1000:.1f} MB".replace(".", ",")


# ---- starting a command


@contextlib.contextmanager
def alone():
    """Only one command at a time may close, open or replace the site."""
    RUN.mkdir(exist_ok=True)
    with open(RUN / "lock", "a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            lock.seek(0)
            name, number = (lock.read().split() + ["khác", "?"])[:2]
            raise Failure(f"lệnh {name} đang chạy. Chờ nó xong, hoặc hủy nó: sudo kill -INT {number}") from None
        lock.truncate(0)
        lock.write(f"{Path(sys.argv[0]).name} {os.getpid()}")
        lock.flush()
        yield


def start(name, action):
    """What every command begins and ends with."""
    if os.geteuid():
        sys.exit(f"Cần quyền root: sudo {name}")
    os.umask(0o077)
    try:
        sys.exit(action())
    except Failure as failure:
        sys.exit(f"Dừng lại: {failure}")
    except KeyboardInterrupt:
        sys.exit("\nĐã hủy.")
