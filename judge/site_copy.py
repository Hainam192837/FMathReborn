"""
Everything the site is made of in one zip file, for the owner to take along: the project folder as it is on this
server, with all that git ignores, the settings of the server, the database and the uploaded files. The admin area
(judge/admin/site_copy.py) has the file made in the background and hands it out for a day. Whoever opens the page then
has it deleted, or else deploy/clone/fmath_dump.py does in the night.
"""

import contextlib
import gzip
import os
import shutil
import stat
import subprocess
import tempfile
import time
import zipfile
from datetime import datetime
from glob import glob
from pathlib import Path
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import connection
from django.template.defaultfilters import filesizeformat
from django.utils.translation import gettext as _

KEEP_SECONDS = 24 * 60 * 60
SPARE = 5 * 2**30  # has to stay free on the disk, which the database writes to as well

# What can be left out, with its place in the project folder. "data" is outside of it: the database and the uploads.
PARTS = {
    "tests": ("tmpdata/problems",),
    "git": (".git",),
    "libraries": (".venv", "node_modules"),
    "data": (),
}
# The settings of the server that are not in the project folder, as far as the site may read them
SERVER_FILES = (
    "/etc/fmath",
    "/etc/nginx/sites-available/fmath",
    "/etc/nginx/snippets/cloudflare-realip.conf",
    "/etc/systemd/system/fmath-*",
)
# These hardly get any smaller. Copying them as they are saves most of the time.
PACKED = (".7z", ".bz2", ".gif", ".gz", ".jpeg", ".jpg", ".pack", ".pdf", ".png", ".webp", ".woff2", ".xz", ".zip")
CHUNK = 2**20


class SiteCopyError(Exception):
    pass


def get_root():
    return Path(settings.SITE_COPY_ROOT)


def get_file(name):
    return get_root() / f"{name}.zip"


def clean_up(newest=None):
    """Delete the files that are older than a day, and all the others once there is a new one."""
    for path in get_root().glob("fmath-*"):
        with contextlib.suppress(FileNotFoundError):
            if newest not in (None, path) or time.time() - path.stat().st_mtime > KEEP_SECONDS:
                path.unlink()


# ---------- What there is ----------


def walk(path, name, skipped=()):
    """A file, or a folder with all that is in it: the path, the name in the copy and the status. Links stay links."""
    if path in skipped:
        return
    try:
        status = os.lstat(path)
        inside = os.listdir(path) if stat.S_ISDIR(status.st_mode) and os.access(path, os.R_OK | os.X_OK) else ()
    except FileNotFoundError:  # deleted just now
        return
    yield path, name, status
    for entry in sorted(inside):
        yield from walk(f"{path}/{entry}", f"{name}/{entry}", skipped)


def get_places(parts):
    return {f"{settings.BASE_DIR}/{place}" for part in parts for place in PARTS[part]}


def walk_code(without=PARTS):
    yield from walk(str(settings.BASE_DIR), settings.BASE_DIR.name, {*get_places(without), str(get_root())})
    for pattern in SERVER_FILES:
        for path in sorted(glob(pattern)):
            yield from walk(path, f"server{path}")


def walk_uploads():
    yield from walk(str(settings.MEDIA_ROOT).rstrip("/"), "uploads", {str(get_root())})


def add_up(files):
    return sum(status.st_size for _path, _name, status in files if stat.S_ISREG(status.st_mode))


def measure():
    """How many bytes each part has on the disk, with "code" for what is in every copy."""
    sizes = {"code": add_up(walk_code())}
    for part in PARTS:
        sizes[part] = sum(add_up(walk(place, "")) for place in get_places([part]))
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT SUM(data_length + index_length) FROM information_schema.tables WHERE table_schema = DATABASE()"
        )
        sizes["data"] = add_up(walk_uploads()) + int(cursor.fetchone()[0] or 0)
    return sizes


# ---------- Making the file ----------


def make_entry(name, status):
    """A zip file keeps the time without a time zone, so it gets that of the site's members."""
    moment = datetime.fromtimestamp(status.st_mtime, ZoneInfo(settings.DEFAULT_USER_TIME_ZONE))
    name = os.fsencode(name).decode(errors="replace")
    entry = zipfile.ZipInfo(name, max(moment.timetuple()[:6], (1980, 1, 1, 0, 0, 0)))
    entry.create_system = 3  # Unix, which the next line needs to be understood
    entry.external_attr = status.st_mode << 16
    return entry


def add_file(archive, path, name, status, report):
    """Files that change meanwhile, like logs, are taken as they are when it is their turn."""
    if stat.S_ISLNK(status.st_mode):
        archive.writestr(make_entry(name, status), os.fsencode(os.readlink(path)))
    elif stat.S_ISDIR(status.st_mode):
        archive.writestr(make_entry(f"{name}/", status), b"")
        if not os.access(path, os.R_OK | os.X_OK):
            raise PermissionError(path)
    elif stat.S_ISREG(status.st_mode):
        with open(path, "rb") as source:
            entry = make_entry(name, status)
            entry.file_size = status.st_size
            if not name.lower().endswith(PACKED):
                entry.compress_type = zipfile.ZIP_DEFLATED
            with archive.open(entry, "w") as target:
                while chunk := source.read(CHUNK):
                    target.write(chunk)
                    report(len(chunk))


def add_database(archive, name):
    """The same dump as that of deploy/clone/fmath_server.py, so that `fmath-dump --khoi-phuc` can load it."""
    database = settings.DATABASES["default"]
    command = ["mysqldump", "--single-transaction", "--routines", "--triggers", "--events", "--no-tablespaces"]
    command += ["--default-character-set=utf8mb4", f"--host={database['HOST']}", f"--user={database['USER']}"]
    command += [f"--port={database['PORT']}"] if database["PORT"] else []
    with tempfile.TemporaryFile() as errors:
        dump = subprocess.Popen(
            [*command, database["NAME"]],
            stdout=subprocess.PIPE,
            stderr=errors,
            env={**os.environ, "MYSQL_PWD": database["PASSWORD"]},
        )
        with dump, archive.open(name, "w") as file, gzip.GzipFile(fileobj=file, mode="wb") as packed:
            shutil.copyfileobj(dump.stdout, packed)
        if dump.returncode:
            errors.seek(0)
            problem = errors.read()[-300:].decode(errors="replace").strip()
            raise SiteCopyError(_("The database could not be dumped: %s") % problem)


def make(name, parts, report):
    """
    Write a copy with these parts besides the code. report(done, total) hears about twice a second how many bytes have
    been read, and may raise something to stop it. Returns what had to be left out because the site may not read it.
    """

    def get_files():
        yield from walk_code(without=[part for part in PARTS if part not in parts])
        if "data" in parts:
            yield from walk_uploads()

    total = add_up(get_files())
    root = get_root()
    root.mkdir(mode=0o750, parents=True, exist_ok=True)
    if shutil.disk_usage(root).free < total + SPARE:
        raise SiteCopyError(_("There is not enough room on the disk of the server for %s.") % filesizeformat(total))

    done, reported = 0, 0

    def add_done(size):
        nonlocal done, reported
        done += size
        if time.monotonic() - reported > 0.5:
            reported = time.monotonic()
            report(min(done, total), total)

    left_out = []
    unfinished = root / f"{name}.dang-ghi"
    # The web server hands the file out and belongs to the group of the folder
    file = os.open(unfinished, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o640)
    try:
        with open(file, "w+b") as file, zipfile.ZipFile(file, "w") as archive:
            for path, inside, status in get_files():
                try:
                    add_file(archive, path, f"{name}/{inside}", status, add_done)
                except FileNotFoundError:
                    pass
                except PermissionError:
                    left_out.append(path)
            if "data" in parts:
                add_database(archive, f"{name}/database.sql.gz")
        unfinished.rename(get_file(name))
    finally:
        unfinished.unlink(missing_ok=True)
    return left_out
