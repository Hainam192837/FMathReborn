"""Small pieces of HTML for the cells of admin lists."""

from django.utils.formats import number_format
from django.utils.html import format_html
from django.utils.translation import gettext

from judge.admin_panel import get_result_class


def site_link(obj):
    """An icon that opens the page of the object on the site."""
    return format_html(
        '<a class="row-icon" href="{0}" target="_blank" rel="noopener" title="{1}" aria-label="{1}: {2}">'
        '<i class="fa-solid fa-arrow-up-right-from-square" aria-hidden="true"></i></a>',
        obj.get_absolute_url(),
        gettext("View on site"),
        obj,
    )


def row_link(url, text, css_class=""):
    return format_html('<a class="row-btn {}" href="{}">{}</a>', css_class, url, text)


def result_cell(code, name):
    """The coloured square of a result and its name, as on the page of a submission."""
    if not code:
        return "-"
    css_class = get_result_class(code)
    return format_html(
        '<span class="table-verdict"><span class="cell {}" aria-hidden="true">{}</span>{}</span>',
        css_class,
        "…" if css_class == "cell-running" else code,
        str(name).removesuffix(f" ({code})"),
    )


def seconds(value):
    return "-" if value is None else f"{number_format(value, 2)}\xa0s"


def kilobytes(value):
    if value is None:
        return "-"
    if value < 1000:
        return f"{number_format(value, 0)}\xa0KB"
    return f"{number_format(value / 1024, 2)}\xa0MB"
