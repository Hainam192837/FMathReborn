from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.timesince import timeuntil
from django.utils.translation import gettext_lazy as _

from judge.models.problem import Problem
from judge.models.profile import Organization, Profile

__all__ = ["Homework"]


class HomeworkQuerySet(models.QuerySet):
    def open_for(self, profile):
        """What the person still has to hand in, the nearest deadline first. Teachers have nothing to hand in."""
        return (
            self.filter(organization__member=profile, deadline__gt=timezone.now())
            .exclude(organization__admins=profile)
            .order_by("deadline", "id")
        )


class Homework(models.Model):
    """Problems that the admin of an organization wants its members to solve before a deadline."""

    organization = models.ForeignKey(
        Organization, verbose_name=_("organization"), related_name="homework", on_delete=models.CASCADE
    )
    title = models.CharField(_("title"), max_length=100)
    note = models.TextField(_("note"), max_length=1000, blank=True)
    problems = models.ManyToManyField(Problem, verbose_name=_("problems"), related_name="homework")
    deadline = models.DateTimeField(_("deadline"), db_index=True)
    author = models.ForeignKey(
        Profile, verbose_name=_("author"), null=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_on = models.DateTimeField(_("creation date"), auto_now_add=True)

    objects = HomeworkQuerySet.as_manager()

    class Meta:
        verbose_name = _("homework")
        verbose_name_plural = _("homework")

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("homework", args=[self.organization_id, self.organization.slug, self.id])

    @property
    def is_over(self):
        return self.deadline <= timezone.now()

    @property
    def time_left(self):
        """In one unit, for example "3 days"."""
        return timeuntil(self.deadline, depth=1)
