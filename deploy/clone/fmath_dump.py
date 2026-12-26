#!/usr/bin/python3 -IB
"""Dump the site's database to a file, or put such a file back.

`sudo fmath-dump` writes the whole database to a new file in /home/ubuntu/fmath-db. The site stays open.
`sudo fmath-dump --khoi-phuc FILE` replaces the database by that file. The site is closed meanwhile, and
the database that was there is dumped first: it comes back if the file cannot be loaded.

Every night fmath-dump.timer runs `fmath-dump --hang-ngay`, which also sends the dump by Telegram once that is
set up in the admin area of the site (judge/backup.py), and deletes old files of judge/site_copy.py.
"""

import argparse
import contextlib
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fmath_server as server
from fmath_server import Failure, say, sql

NEEDED = {"auth_user", "django_migrations", "judge_problem", "judge_profile", "judge_submission"}
DAILY = re.compile(r"fmath-\d{8}-\d{6}-hang-ngay\.sql\.gz")
KEEP = 30  # daily dumps on this machine; the others are only deleted by hand


def inspect(path):
    """Read a dump from start to end. Returns the number of its tables and when it was made."""
    if not path.is_file():
        raise Failure(f"không có file {path}")
    tables = set()
    last = b""
    reader = subprocess.Popen(["zcat", "-f", path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    with reader.stdout:
        for line in reader.stdout:
            if line.startswith(b"CREATE TABLE `"):
                tables.add(line.split(b"`")[1].decode())
            elif line.startswith((b"CREATE DATABASE", b"USE `")):
                reader.kill()
                raise Failure(f"{path.name} chọn sẵn một database khác. Dump lại mà không có --databases")
            if line.strip():
                last = line
    if reader.wait() or not last.startswith(b"-- Dump completed"):
        raise Failure(f"{path.name} bị hỏng hoặc chưa đủ, không nạp được")
    if missing := NEEDED - tables:
        raise Failure(f"{path.name} không phải database của FMath, thiếu bảng {', '.join(sorted(missing))}")
    return len(tables), last.decode().rpartition(" on ")[2].strip() or "không rõ lúc nào"


def load(path, name):
    """Make the database anew from a dump."""
    sql(server.empty_database(name))
    reader = subprocess.Popen(["zcat", "-f", path], stdout=subprocess.PIPE)
    command = ["mysql", "--sandbox", "--default-character-set=utf8mb4", name]  # no shell commands from the file
    done = subprocess.run(command, stdin=reader.stdout, capture_output=True, text=True)
    reader.stdout.close()
    if reader.wait() or done.returncode:
        raise Failure(done.stderr.strip().rpartition("\n")[2] or "không đọc hết được file")


def cancel(*_):
    raise KeyboardInterrupt


def finish_undisturbed():
    """From here on Ctrl+C would only leave the site closed."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, signal.SIG_IGN)


def restore(path):
    name = server.database()[0]
    tables, made = inspect(path)
    try:
        there = server.in_words(server.counts(name))
    except Failure:
        there = "bị hỏng hoặc thiếu bảng"
    say(f"{path.name}: {tables} bảng, dump lúc {made}.")
    say(f"Nạp file này sẽ thay toàn bộ database đang có ({there}).")
    say("Site đóng trong lúc nạp, và database đang có được dump lại trước.")
    with contextlib.suppress(EOFError):
        if input('Gõ "thay" để tiếp tục: ').strip().lower() == "thay":
            return replace(path, name)
    raise Failure("không thay gì cả")


def replace(path, name):
    signal.signal(signal.SIGTERM, cancel)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)  # goes on when the terminal closes
    stay_closed = server.is_closed()
    saved = loaded = None
    try:
        server.close_site(name)
        server.run("systemctl", "stop", *server.UNITS)  # with the bridge, which remembers things from the database
        if server.has_database(name):
            saved = server.dump_database(name, "-truoc-khi-khoi-phuc")
            say(f"Database đang có được giữ ở {saved}")
    except BaseException:
        finish_undisturbed()
        if not stay_closed:
            server.open_site()
            say("Site đã mở lại, database vẫn như cũ.")
        raise

    say("Đang nạp…")
    try:
        load(path, name)
        server.in_site("manage.py", "migrate", "--noinput")  # for a dump from an older version of the site
        loaded = True
    except (Failure, KeyboardInterrupt) as problem:
        finish_undisturbed()
        say(f"Không nạp được: {str(problem) or 'đã bị hủy'}")
        if saved is None:
            raise Failure("site vẫn đóng vì chưa có database nào dùng được") from None
        say("Đang đưa database cũ trở lại…")
        try:
            load(saved, name)
        except Failure as worse:
            again = f"Site vẫn đóng. Nạp lại: sudo fmath-dump --khoi-phuc {saved}"
            raise Failure(f"không đưa lại được database cũ: {worse}. {again}") from None

    finish_undisturbed()
    # the site keeps logins and more in its cache, which belong to the database from before
    server.in_site("-c", "import django; django.setup(); from django.core.cache import cache; cache.clear()")
    if loaded:
        say(f"Đã nạp xong: {server.in_words(server.counts(name))}.")
    if stay_closed:
        say("Site vẫn đóng như trước. Mở lại: sudo fmath-bao-tri tat")
    else:
        server.open_site()
        say("Site đã mở lại.")
    if not loaded:
        raise Failure("database vẫn như trước khi nạp")


def dump():
    name = server.database()[0]
    path = server.dump_database(name)
    say(f"Đã dump database: {path} ({server.size(path)})")
    say(f"Trong đó có {server.in_words(server.counts(name))}.")
    say("File có email và mật khẩu đã mã hóa của thành viên, đừng gửi cho ai.")
    say(f"Khi cần nạp lại: sudo fmath-dump --khoi-phuc {path}")


def delete_site_copies():
    """The super admin can download the whole site as one file for a day, with every password in it."""
    for path in server.COPIES.glob("fmath-*"):
        with contextlib.suppress(FileNotFoundError):  # the page deletes them too
            if time.time() - path.stat().st_mtime > 24 * 60 * 60:
                path.unlink()


def daily():
    delete_site_copies()
    if server.is_closed():
        closed = server.CLOSED.stat().st_mtime
        if any(path.stat().st_mtime > closed for path in server.DUMPS.glob("*.sql.gz")):
            # Nothing changes any more. The site may even run on another machine by now, which sends its own.
            say("Site đang đóng và đã có bản dump từ lúc đóng, nên không dump thêm.")
            return
    try:
        path = server.dump_database(server.database()[0], "-hang-ngay")
        try:
            inspect(path)
        except Failure:
            path.unlink()
            raise
    except Failure as failure:
        with contextlib.suppress(Failure):
            server.in_site("manage.py", "send_dump", "--problem", str(failure))
        raise
    say(f"Đã dump database: {path} ({server.size(path)})")
    dumps = sorted(path for path in server.DUMPS.iterdir() if DAILY.fullmatch(path.name))
    for old in dumps[:-KEEP]:
        old.unlink()
    say(server.in_site("manage.py", "send_dump", path).strip())


def main():
    parser = argparse.ArgumentParser(
        prog="fmath-dump",
        description=f"Dump toàn bộ database của FMath ra một file trong {server.DUMPS}. Site vẫn chạy bình thường.",
        epilog="Bản dump không có bộ test, ảnh và file cấu hình: những thứ đó không nằm trong database.",
        add_help=False,
    )
    parser.add_argument("-h", "--help", action="help", help="xem hướng dẫn này")
    parser.add_argument(
        "--khoi-phuc",
        type=Path,
        metavar="FILE",
        help="thay database đang có bằng file dump này (.sql.gz hoặc .sql), site đóng trong lúc nạp",
    )
    parser.add_argument(
        "--hang-ngay",
        action="store_true",
        help=f"dump, giữ {KEEP} bản hằng ngày mới nhất, rồi gửi qua Telegram nếu đã bật trong trang quản trị. "
        "fmath-dump.timer chạy lệnh này mỗi đêm",
    )
    options = parser.parse_args()

    def work():
        if options.hang_ngay:
            return daily()
        if options.khoi_phuc is None:
            return dump()
        with server.alone():
            restore(options.khoi_phuc.resolve())

    server.start("fmath-dump", work)


if __name__ == "__main__":
    main()
