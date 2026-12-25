from django.core.management.base import BaseCommand, CommandError

from judge.models import Profile


class Command(BaseCommand):
    help = "turns off two-factor login for somebody who lost both the phone and the backup codes"

    def add_arguments(self, parser):
        parser.add_argument("name", help="username")

    def handle(self, *args, **options):
        try:
            profile = Profile.objects.get(user__username=options["name"])
        except Profile.DoesNotExist:
            raise CommandError("There is nobody called %s" % options["name"])
        if not profile.is_totp_enabled:
            raise CommandError("%s does not use two-factor login" % options["name"])
        profile.turn_off_two_factor()
        self.stdout.write("%s logs in with the password alone from now on" % options["name"])
