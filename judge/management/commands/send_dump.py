import contextlib
import time
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.utils.translation import gettext as _

from judge.backup import send_dump, tell
from judge.models import TelegramBackup
from judge.utils.telegram import TelegramError, TelegramUnavailable

PAUSES = (30, 120, 600)  # seconds before each new try


class Command(BaseCommand):
    help = "sends a dump of the database by Telegram, if that is on in the admin area. fmath-dump does this every night"

    def add_arguments(self, parser):
        parser.add_argument("dump", type=Path, nargs="?")
        parser.add_argument("--problem", help="there is no dump, and this is why: send the reason instead")

    def handle(self, *args, **options):
        backup = TelegramBackup.load()
        if not backup.enabled:
            self.stdout.write(_("Sending by Telegram is off."))
            return
        try:
            if options["problem"]:
                problem = _("Tonight's backup failed: %s") % options["problem"]
                backup.note(problem=problem)
                self.keep_trying(tell, problem)
            else:
                self.keep_trying(send_dump, options["dump"])
        except TelegramError as error:
            with contextlib.suppress(TelegramError):
                tell(_("Tonight's dump could not be sent: %s") % error)
            raise CommandError(str(error))
        self.stdout.write(_("Sent by Telegram."))

    def keep_trying(self, send, what):
        for pause in PAUSES:
            try:
                return send(what)
            except TelegramUnavailable:
                time.sleep(pause)
        send(what)
