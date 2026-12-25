from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

__all__ = ["DatabaseChange"]


class DatabaseChange(models.Model):
    """
    What was changed on the database pages of the admin area, with the old values, so that it can be undone. Values are
    kept as the text that the pages show, or null. There is no permission to hand out for this: only the super admin
    can open the pages.
    """

    ADDED, CHANGED, DELETED, SQL = "A", "C", "D", "S"
    ACTIONS = (
        (ADDED, _("Added")),
        (CHANGED, _("Changed")),
        (DELETED, _("Deleted")),
        (SQL, _("SQL")),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.SET_NULL, null=True, related_name="+")
    time = models.DateTimeField(auto_now_add=True, db_index=True)
    action = models.CharField(max_length=1, choices=ACTIONS)
    table = models.CharField(max_length=64, blank=True)
    key = models.JSONField(default=list)  # the values of the primary key, after the change
    # By column. Of a changed row only the columns that are different.
    before = models.JSONField(null=True)
    after = models.JSONField(null=True)
    statement = models.TextField(blank=True)
    row_count = models.IntegerField(null=True)
    undone_on = models.DateTimeField(null=True)

    class Meta:
        default_permissions = ()
        ordering = ("-id",)
        verbose_name = _("change in the database")
        verbose_name_plural = _("changes in the database")

    def __str__(self):
        return f"{self.get_action_display()} {self.table} {', '.join(map(str, self.key))}".strip()

    @property
    def can_be_undone(self):
        return self.action != self.SQL and self.undone_on is None
