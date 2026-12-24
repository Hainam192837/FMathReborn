import re
from pathlib import Path

from django import template
from django.apps import apps
from django.conf import settings
from django.utils.safestring import SafeData, mark_safe
from django.utils.text import capfirst
from django.utils.timesince import timesince
from django.utils.translation import gettext

from judge.admin_panel import MODEL_NAMES, get_menu, get_overview
from judge.template_context import site_theme

register = template.Library()

# What Django calls a row whose model has no name of its own: "Nonce object (3)".
NAMELESS = re.compile(r"\b[A-Z]\w* object \((\w+)\)")
ASSETS = ("full_style.css", "admin-ui.css", "admin-ui.js")


def get_asset_version():
    """Changes when one of the files does, so that browsers do not keep an old copy."""
    files = [Path(settings.BASE_DIR) / "resources" / name for name in ASSETS]
    return int(max((file.stat().st_mtime for file in files if file.exists()), default=0))


@register.simple_tag(takes_context=True)
def admin_frame(context):
    """What base.html needs on every admin page."""
    request = context.get("request")
    user = getattr(request, "user", None)
    frame = {"version": get_asset_version(), "menu": [], **site_theme(request)}
    if user is not None and user.is_active and user.is_staff and not context.get("is_popup"):
        frame["menu"] = get_menu(request)
    return frame


@register.simple_tag(takes_context=True)
def admin_overview(context):
    return get_overview(context["request"])


@register.filter
def admin_name(opts):
    """The name of a model's list, the same in the menu, the title and the path above it."""
    return MODEL_NAMES.get(opts.label) or capfirst(opts.verbose_name_plural)


@register.filter
def admin_model_name(model):
    return admin_name(model._meta)


@register.filter
def admin_name_one(opts):
    """The name of one row, for "Add …". Some models have no translated name of their own."""
    name = gettext(str(opts.verbose_name)).rstrip(".")
    return name[:1].lower() + name[1:] if name[1:2].islower() else name


@register.filter
def admin_object(obj):
    """The name of a row, or its number when the model has none."""
    return NAMELESS.sub(lambda match: f"{capfirst(admin_name_one(obj._meta))} {match[1]}", str(obj))


@register.filter
def admin_objects(items):
    """The nested list of what goes when something is deleted, with numbers for the rows that have no name."""
    if isinstance(items, (list, tuple)):
        return [admin_objects(item) for item in items]
    text = NAMELESS.sub(r"\1", str(items))
    return mark_safe(text) if isinstance(items, SafeData) else text


@register.filter
def since(moment):
    """How long ago, in one unit: "9 hours", not "9 hours, 52 minutes"."""
    return timesince(moment, depth=1)


@register.filter
def admin_counts(model_count):
    """What goes when something is deleted, without the tables that only link two models."""
    links = {
        str(model._meta.verbose_name_plural)
        for model in apps.get_models(include_auto_created=True)
        if model._meta.auto_created
    }
    return [(name, count) for name, count in model_count if str(name) not in links]


@register.filter
def admin_text(text):
    """A field or column name. Those that Django makes out of the field's code are not translated by themselves."""
    if "<" in str(text) or not str(text).strip():
        return text
    text = str(text).strip()
    translated = gettext(text)
    if translated == text:
        translated = gettext(capfirst(text))
    return capfirst(translated)
