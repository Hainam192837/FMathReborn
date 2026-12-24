"""
Sends dumps of the database to Telegram, each locked in a zip file. Every night deploy/clone/fmath_dump.py makes a dump
and runs the command send_dump for it. The bot and the password are set in the admin area.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils.translation import gettext as _

from judge.models import Problem, Profile, Submission, TelegramBackup
from judge.utils import telegram
from judge.utils.locked_zip import lock
from judge.utils.telegram import TelegramError

DUMPS = settings.BASE_DIR.parent / "fmath-db"  # the same as in deploy/clone/fmath_server.py


def newest_dump():
    return max(DUMPS.glob("fmath-*.sql.gz"), key=lambda path: path.stat().st_mtime, default=None)


def send_dump(path):
    backup = TelegramBackup.load()
    try:
        size = path.stat().st_size
        if size > telegram.MAX_FILE - 1000:  # what the zip file adds
            raise TelegramError(
                _("The dump has %d MB, and a bot may send 50 MB at most. It is on the server: %s")
                % (size / 1_000_000, path)
            )
        # Nobody is logged in at night, so there is no user's time zone to go by
        made = datetime.fromtimestamp(path.stat().st_mtime, ZoneInfo(settings.DEFAULT_USER_TIME_ZONE))
        # The short name of the day's dump. The .sql.gz inside is what fmath-dump --khoi-phuc takes.
        name = path.name.removesuffix(".sql.gz").removesuffix("-hang-ngay")
        caption = _(
            "Database of %(site)s, dumped at %(time)s. The site now has %(users)d members, %(problems)d problems and "
            "%(submissions)d submissions."
        ) % {
            "site": settings.SITE_NAME,
            "time": made.strftime("%H:%M %d/%m/%Y"),
            "users": Profile.objects.count(),
            "problems": Problem.objects.count(),
            "submissions": Submission.objects.count(),
        }
        file = lock(f"{name}.sql.gz", path.read_bytes(), backup.zip_password, made)
        telegram.call(
            backup.bot_token,
            "sendDocument",
            files={"document": (f"{name}.zip", file, "application/zip")},
            chat_id=backup.chat_id,
            caption=caption,
        )
    except TelegramError as error:
        backup.note(problem=str(error))
        raise
    backup.note()


def tell(text):
    backup = TelegramBackup.load()
    telegram.call(backup.bot_token, "sendMessage", chat_id=backup.chat_id, text=text)
