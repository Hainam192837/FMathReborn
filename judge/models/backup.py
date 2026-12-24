from django.core.validators import MinLengthValidator, RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

__all__ = ["TelegramBackup"]


class TelegramBackup(models.Model):
    """
    Where the dump of every night goes, see judge/backup.py. There is one row of this. It holds secrets, so there is no
    permission to hand out for it: only the super admin can open its page.
    """

    bot_token = models.CharField(
        _("bot token"),
        max_length=100,
        blank=True,
        validators=[
            RegexValidator(
                r"^\d+:[A-Za-z0-9_-]{30,}$",
                _("This is not a bot token. A token is a number, a colon and about 35 letters and digits."),
            )
        ],
    )
    chat_id = models.CharField(
        _("chat that gets the file"),
        max_length=40,
        blank=True,
        validators=[RegexValidator(r"^(-?\d+|@\w{4,})$", _("This is not the number of a chat."))],
    )
    zip_password = models.CharField(
        _("password of the zip file"),
        max_length=100,
        blank=True,
        validators=[
            MinLengthValidator(10),
            # Programs do not agree on how to read anything else in the password of a zip file
            RegexValidator(r"^[!-~]*$", _("Use only letters without accents, digits and symbols, and no spaces.")),
        ],
    )
    enabled = models.BooleanField(_("send every night"), default=False)
    tried_on = models.DateTimeField(null=True, editable=False)
    sent_on = models.DateTimeField(null=True, editable=False)
    problem = models.TextField(blank=True, editable=False)

    class Meta:
        default_permissions = ()
        verbose_name = _("backup by Telegram")
        verbose_name_plural = _("backups by Telegram")

    def __str__(self):
        return "Telegram"

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]

    def note(self, problem=""):
        """Remember how sending went. The page in the admin area shows it."""
        self.tried_on = timezone.now()
        self.problem = problem
        if not problem:
            self.sent_on = self.tried_on
        self.save(update_fields=["tried_on", "sent_on", "problem"])
