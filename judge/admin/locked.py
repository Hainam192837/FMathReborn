"""
The lock on the pages of the admin area that lead to everything on the site: the database and the copy of all files.
They belong to the super admin (register them with super_admin_only), ask for the password again and keep out scripts
that run on other pages of the site.
"""

from functools import wraps
from time import time

from django.contrib import admin
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

OPEN = "database_open"  # in the session: when the person last did something here after giving the password
OPEN_SECONDS = 30 * 60
TRIES, TRIES_SECONDS = 5, 15 * 60


class LockedAdmin(admin.ModelAdmin):
    """Instead of the usual lists and forms for its model it has the pages that get_urls() makes with locked_path()."""

    title = ""
    unlock_reason = ""
    unlock_button = ""

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    has_module_permission = has_change_permission = has_view_permission

    def locked_path(self, route, view, name, ask=True):
        view = self.admin_site.admin_view(self.guard(view, ask))
        return path(route, view, name=f"judge_{self.opts.model_name}_{name}")

    def guard(self, view, ask=True):
        @wraps(view)
        @sensitive_post_parameters()  # or a page that fails would mail them to the admins
        def guarded(request, *args, **kwargs):
            if not self.has_change_permission(request):
                raise PermissionDenied()
            # A script on another page of the site, planted by somebody who may write HTML, would run with the rights
            # of whoever opens it. It can fetch pages or put them in a frame, but not pass as a page being opened.
            if request.headers.get("Sec-Fetch-Dest", "document") != "document":
                raise PermissionDenied()
            response = None
            idle = time() - request.session.get(OPEN, 0)
            if ask and idle > OPEN_SECONDS:
                response = self.ask_password(request)
            elif ask and idle > 60:
                request.session[OPEN] = int(time())
            if response is None:
                response = view(request, *args, **kwargs)
            # It can open the page in a new window too. This makes the browser cut the two apart, or it could read it.
            response["Cross-Origin-Opener-Policy"] = "noopener-allow-popups"
            return response

        return guarded

    def ask_password(self, request):
        """
        The page that asks for the password again. It sends along whatever was posted, so that a form that was open for
        too long is not lost. Returns None if the page that the person wanted can go ahead.
        """
        problem = ""
        if not request.user.has_usable_password():
            problem = _("Your account has no password yet. Set one first.")
        elif "_password" in request.POST:
            tries = f"database:tries:{request.user.pk}"
            cache.add(tries, 0, TRIES_SECONDS)
            if cache.incr(tries) > TRIES:
                problem = _("Too many wrong passwords. Try again in 15 minutes.")
            elif request.user.check_password(request.POST["_password"]):
                cache.delete(tries)
                request.session[OPEN] = int(time())
                return None if "_resend" in request.POST else HttpResponseRedirect(request.get_full_path())
            else:
                problem = _("That is not your password.")
        hidden = [
            (name, value)
            for name, values in request.POST.lists()
            for value in values
            if name not in ("csrfmiddlewaretoken", "_password", "_resend")
        ]
        resend = request.method == "POST" and ("_password" not in request.POST or "_resend" in request.POST)
        return self.render(
            request,
            "unlock",
            title=self.title,
            reason=self.unlock_reason,
            button=self.unlock_button,
            problem=problem,
            hidden=hidden,
            resend=resend,
        )

    @method_decorator(require_POST)
    def lock_view(self, request):
        request.session.pop(OPEN, None)
        return HttpResponseRedirect(reverse("admin:index"))

    def render(self, request, template, **context):
        context = {**self.admin_site.each_context(request), "opts": self.opts, **context}
        # The page for the password is the same everywhere
        templates = [f"admin/judge/{self.opts.model_name}/{template}.html", f"admin/{template}.html"]
        return TemplateResponse(request, templates, context)
