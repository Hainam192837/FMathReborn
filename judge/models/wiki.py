from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from judge.models.problem import Problem

__all__ = ["WikiPage"]


class WikiPage(models.Model):
    ALGORITHM = "algorithm"
    FORMULA = "formula"
    TIP = "tip"
    FUNCTION = "function"
    SECTIONS = (
        (ALGORITHM, _("Algorithms")),
        (FORMULA, _("Formulas to remember")),
        (TIP, _("Tips")),
        (FUNCTION, _("Functions to remember")),
    )

    title = models.CharField(_("title"), max_length=100)
    slug = models.SlugField(
        _("slug"), unique=True, help_text=_("The end of the page's address. Leave it empty to make it from the title.")
    )
    section = models.CharField(_("section"), max_length=10, choices=SECTIONS, default=ALGORITHM)
    topic = models.CharField(
        _("topic"),
        max_length=50,
        blank=True,
        help_text=_("Pages of a section with the same topic stand together, in the order of their numbers."),
    )
    order = models.PositiveIntegerField(_("order"), default=0)
    visible = models.BooleanField(_("public visibility"), default=True)
    summary = models.CharField(_("summary"), max_length=200, help_text=_("One sentence for the list of pages."))
    keywords = models.CharField(
        _("other names"),
        max_length=200,
        blank=True,
        help_text=_('Words the search also finds the page by, e.g. "bfs".'),
    )
    content = models.TextField(_("content"))
    problems = models.ManyToManyField(Problem, verbose_name=_("problems to practise on"), blank=True)
    updated_on = models.DateTimeField(_("last change"), auto_now=True)

    class Meta:
        ordering = ("order", "title")
        verbose_name = _("wiki page")
        verbose_name_plural = _("wiki pages")

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("wiki_page", args=[self.slug])
