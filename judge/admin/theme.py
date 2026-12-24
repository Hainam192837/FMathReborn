from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import render
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from judge.models import MiscConfig, Problem, SiteTheme
from judge.themes import CONFIG_KEY, PREVIEW_SESSION_KEY, THEMES, THEMES_BY_SLUG, get_active_theme, get_previewed_theme
from judge.utils.problems import get_topic_map


class SiteThemeAdmin(admin.ModelAdmin):
    """One page with a card per theme, instead of the usual list of rows and edit form."""

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_urls(self):
        def view(func):
            return self.admin_site.admin_view(func)

        # The usual edit pages stay out on purpose: they would open every row of MiscConfig to whoever may pick a theme.
        return [
            path("", view(self.changelist_view), name="judge_sitetheme_changelist"),
            path("leave/", view(self.leave_view), name="judge_sitetheme_leave"),
            path("<slug:slug>/activate/", view(self.activate_view), name="judge_sitetheme_activate"),
            path("<slug:slug>/try/", view(self.try_view), name="judge_sitetheme_try"),
            path("<slug:slug>/sample/", view(self.sample_view), name="judge_sitetheme_sample"),
        ]

    def _check_permission(self, request):
        if not self.has_change_permission(request):
            raise PermissionDenied()

    def _get_theme(self, slug):
        try:
            return THEMES_BY_SLUG[slug]
        except KeyError:
            raise Http404()

    def _back(self, request):
        target = request.POST.get("next", "")
        if not url_has_allowed_host_and_scheme(target, {request.get_host()}, require_https=request.is_secure()):
            target = reverse("admin:judge_sitetheme_changelist")
        return HttpResponseRedirect(target)

    def changelist_view(self, request, extra_context=None):
        self._check_permission(request)
        context = {
            **self.admin_site.each_context(request),
            "title": _("Site theme"),
            "opts": self.model._meta,
            "themes": THEMES,
            "active_theme": get_active_theme(),
            "previewed_theme": get_previewed_theme(request),
            **(extra_context or {}),
        }
        return TemplateResponse(request, "admin/judge/sitetheme/change_list.html", context)

    @method_decorator(xframe_options_sameorigin)
    def sample_view(self, request, slug):
        """A small page in the colours of the theme, shown inside its card."""
        self._check_permission(request)
        context = {
            "theme": self._get_theme(slug),
            "problem_count": Problem.get_public_problems().count,
            "topics": get_topic_map()[:3],
        }
        return render(request, "theme-sample.html", context)

    @method_decorator(require_POST)
    def activate_view(self, request, slug):
        self._check_permission(request)
        theme = self._get_theme(slug)
        # Saved as a MiscConfig, because signals do not hear about saves of the proxy model.
        config = MiscConfig.objects.filter(key=CONFIG_KEY).order_by("id").first() or MiscConfig(key=CONFIG_KEY)
        config.value = theme.slug
        config.save()
        request.session.pop(PREVIEW_SESSION_KEY, None)
        self.log_change(request, SiteTheme.objects.get(pk=config.pk), theme.slug)
        messages.success(request, _("Everyone now sees the theme %(theme)s.") % {"theme": theme.name})
        return self._back(request)

    @method_decorator(require_POST)
    def try_view(self, request, slug):
        self._check_permission(request)
        request.session[PREVIEW_SESSION_KEY] = self._get_theme(slug).slug
        return HttpResponseRedirect(reverse("home"))

    @method_decorator(require_POST)
    def leave_view(self, request):
        request.session.pop(PREVIEW_SESSION_KEY, None)
        return self._back(request)
