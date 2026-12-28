from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from judge.models.problem import Problem
from judge.models.wiki import WikiPage

__all__ = ["PathStage"]


class PathStage(models.Model):
    """A stage of the learning path: some pages of the wiki to read, then problems from easy to hard."""

    title = models.CharField(_("title"), max_length=100)
    slug = models.SlugField(
        _("slug"), unique=True, help_text=_("The end of the page's address. Leave it empty to make it from the title.")
    )
    part = models.CharField(
        _("part of the path"), max_length=50, help_text=_("Stages with the same name here stand under one heading.")
    )
    order = models.PositiveIntegerField(
        _("order"), default=0, help_text=_("The path goes from small to large numbers.")
    )
    visible = models.BooleanField(_("public visibility"), default=True)
    summary = models.CharField(
        _("summary"), max_length=200, help_text=_("One sentence: what one can do after this stage.")
    )
    pages = models.ManyToManyField(
        WikiPage, verbose_name=_("wiki pages to read first"), blank=True, related_name="stages"
    )
    problems = models.ManyToManyField(
        Problem,
        verbose_name=_("problems"),
        blank=True,
        related_name="path_stages",
        help_text=_("They always stand from few points to many. Only public problems are shown."),
    )

    class Meta:
        ordering = ("order", "title")
        verbose_name = _("stage of the learning path")
        verbose_name_plural = _("learning path")

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("learning_stage", args=[self.slug])
