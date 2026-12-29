from django.contrib import admin
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from judge.admin.cells import site_link
from judge.admin.wiki import SlugFromTitleForm


# Without the list of old versions that other pages have: the files of an old version are deleted
class VideoAdmin(admin.ModelAdmin):
    fieldsets = (
        (None, {"fields": ("title", "slug", "summary", "file", "poster", "steps")}),
        (_("Where it stands"), {"fields": ("page", "problem", "order", "visible")}),
    )
    list_display = ("title", "show_length", "show_place", "order", "visible", "show_public")
    list_editable = ("order",)
    list_filter = ("visible",)
    list_select_related = ("page", "problem")
    ordering = ("order",)
    search_fields = ("title", "summary", "problem__code", "page__title")
    autocomplete_fields = ("page", "problem")
    form = SlugFromTitleForm

    def save_model(self, request, obj, form, change):
        old = {name: form.initial.get(name) for name in ("file", "poster") if name in form.changed_data}
        super().save_model(request, obj, form, change)
        for name, file in old.items():
            if file:
                transaction.on_commit(lambda file=file: file.storage.delete(file.name))

    def show_length(self, obj):
        return obj.length

    show_length.short_description = _("Length")
    show_length.admin_order_field = "seconds"

    def show_place(self, obj):
        # Together in one column: most videos have only one of them
        return " / ".join(str(place) for place in (obj.page, obj.problem) if place) or "-"

    show_place.short_description = _("Where it stands")

    def show_public(self, obj):
        return site_link(obj)

    show_public.short_description = ""
