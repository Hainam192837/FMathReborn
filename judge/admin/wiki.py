from django.forms import ModelForm
from django.urls import reverse_lazy
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from reversion.admin import VersionAdmin
from unidecode import unidecode

from judge.admin.cells import site_link
from judge.widgets import AdminMartorWidget


class SlugFromTitleForm(ModelForm):
    """The end of the address may stay empty, then it is made from the title."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slug"].required = False

    def clean(self):
        data = super().clean()
        if "slug" in data and not data["slug"]:
            # Not in the browser as elsewhere: Django makes "djng-dji" of "Đường đi"
            data["slug"] = slugify(unidecode(data.get("title", "")))[:50].strip("-")
            if not data["slug"] and "title" in data:
                self.add_error("slug", _("No address can be made from this title. Write one yourself."))
        return data


class WikiPageForm(SlugFromTitleForm):
    class Meta:
        widgets = {"content": AdminMartorWidget(attrs={"data-markdownfy-url": reverse_lazy("blog_preview")})}


class WikiPageAdmin(VersionAdmin):
    fieldsets = (
        (None, {"fields": ("title", "slug", "section", "topic", "order", "visible", "summary", "keywords")}),
        (_("Content"), {"fields": ("content",)}),
        (_("Practice"), {"fields": ("problems",)}),
    )
    list_display = ("title", "section", "topic", "order", "visible", "updated_on", "show_public")
    list_filter = ("section", "visible")
    ordering = ("section", "order")
    search_fields = ("title", "summary", "keywords")
    autocomplete_fields = ("problems",)
    form = WikiPageForm

    def show_public(self, obj):
        return site_link(obj)

    show_public.short_description = ""
