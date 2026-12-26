"""Pages of the admin area that do something at once instead of showing something."""

from django.utils.html import format_html
from django.views.decorators.http import require_POST


def action_view(model_admin, view):
    """
    For get_urls(). Django does not guard what is added there: without admin_view() any visitor could open the address,
    logged in or not. And if opening it were enough, a picture in a comment that points to it would make the browser of
    every admin who reads the comment do it.
    """
    return model_admin.admin_site.admin_view(require_POST(view))


def action_button(url, text, confirm=""):
    """The button for such a page in a list or a form. admin-ui.js sends the POST."""
    ask = format_html(' data-confirm="{}"', confirm) if confirm else ""
    return format_html('<button type="button" class="row-btn" data-post="{}"{}>{}</button>', url, ask, text)
