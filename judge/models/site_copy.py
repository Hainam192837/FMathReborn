from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from judge.site_copy import get_file

__all__ = ["SiteCopy"]


class SiteCopy(models.Model):
    """
    A zip file with everything on the site, see judge/site_copy.py. The file is there for a day, the row stays to tell
    who took what. There is no permission to hand out for this: only the super admin can open the page.
    """

    name = models.CharField(max_length=40)  # of the file, without .zip
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.SET_NULL, null=True, related_name="+")
    started_on = models.DateTimeField(auto_now_add=True)
    parts = models.JSONField(default=list)
    task_id = models.CharField(max_length=36)
    size = models.BigIntegerField(null=True)  # once the file is complete
    problem = models.TextField(blank=True)
    downloaded_on = models.DateTimeField(null=True)

    class Meta:
        default_permissions = ()
        ordering = ("-id",)
        verbose_name = _("copy of the site")
        verbose_name_plural = _("copies of the site")

    def __str__(self):
        return self.name

    @property
    def is_unfinished(self):
        return self.size is None and not self.problem

    @property
    def is_running(self):
        """After an hour nobody is working on it any more: the server was restarted meanwhile."""
        return self.is_unfinished and timezone.now() - self.started_on < timedelta(hours=1)

    @property
    def is_there(self):
        return self.size is not None and get_file(self.name).is_file()
