from django.utils.translation import gettext_lazy as _
from reversion.admin import VersionAdmin

from judge.admin.cells import site_link
from judge.admin.wiki import SlugFromTitleForm


class PathStageAdmin(VersionAdmin):
    fieldsets = (
        (None, {"fields": ("title", "slug", "part", "order", "visible", "summary")}),
        (_("Practice"), {"fields": ("pages", "problems")}),
    )
    list_display = ("title", "part", "order", "visible", "count_problems", "show_public")
    list_editable = ("order",)
    list_filter = ("part", "visible")
    ordering = ("order",)
    search_fields = ("title", "summary")
    autocomplete_fields = ("pages", "problems")
    form = SlugFromTitleForm

    def count_problems(self, obj):
        return obj.problems.count()

    count_problems.short_description = _("Problems")

    def show_public(self, obj):
        return site_link(obj)

    show_public.short_description = ""
