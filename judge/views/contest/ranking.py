import io
import zipfile
from collections import namedtuple
from datetime import timedelta
from functools import partial
from itertools import chain
from operator import attrgetter

from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.sites.shortcuts import get_current_site
from django.core.exceptions import ObjectDoesNotExist
from django.http import Http404, HttpResponse, HttpResponseBadRequest, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.html import format_html
from django.utils.translation import gettext as _
from django.views.generic import View
from django.views.generic.detail import DetailView, SingleObjectMixin

from judge.models import ContestParticipation, Profile
from judge.themes import get_active_theme
from judge.utils.numbers import trimmed_float
from judge.utils.ranker import ranker
from judge.utils.ranking_image import draw_scoreboard
from judge.utils.timedelta import nice_repr
from judge.utils.views import TitleMixin

from .base import ContestMixin, _find_contest

ContestRankingProfile = namedtuple(
    "ContestRankingProfile",
    "id user css_class username points cumtime tiebreaker organization participation "
    "participation_rating problem_cells result_cell",
)

BestSolutionData = namedtuple("BestSolutionData", "code points time state is_pretested")

RANKING_IMAGE_PAGE_SIZE = 40
RANKING_IMAGE_PANEL_COUNT = 2


def _ranking_image_panel_count(row_count):
    return 1 if row_count <= 20 else RANKING_IMAGE_PANEL_COUNT


def make_contest_ranking_profile(contest, participation, contest_problems):
    def display_user_problem(contest_problem):
        try:
            return contest.format.display_user_problem(participation, contest_problem)
        except (KeyError, TypeError, ValueError):
            return {"has_data": False}

    user = participation.user
    return ContestRankingProfile(
        id=user.id,
        user=user.user,
        css_class=user.css_class,
        username=user.username,
        points=participation.score,
        cumtime=participation.cumtime,
        tiebreaker=participation.tiebreaker,
        organization=user.organization,
        participation_rating=participation.rating.rating if hasattr(participation, "rating") else None,
        problem_cells=[display_user_problem(contest_problem) for contest_problem in contest_problems],
        result_cell=contest.format.display_participation_result(participation),
        participation=participation,
    )


def base_contest_ranking_list(contest, problems, queryset):
    return [
        make_contest_ranking_profile(contest, participation, problems)
        for participation in queryset.select_related("user__user", "rating").defer(
            "user__about", "user__organizations__about"
        )
    ]


def contest_ranking_list(contest, problems):
    return base_contest_ranking_list(
        contest,
        problems,
        contest.users.filter(virtual=0)
        .prefetch_related("user__organizations")
        .order_by("is_disqualified", "-score", "cumtime", "tiebreaker"),
    )


def get_contest_ranking_list(
    request,
    contest,
    participation=None,
    ranking_list=contest_ranking_list,
    show_current_virtual=True,
    ranker=ranker,
):
    problems = list(
        contest.contest_problems.select_related("problem").defer("problem__description").order_by("order"),
    )

    users = ranker(ranking_list(contest, problems), key=attrgetter("points", "cumtime", "tiebreaker"))

    if show_current_virtual:
        if participation is None and request.user.is_authenticated:
            participation = request.profile.current_contest
            if participation is None or participation.contest_id != contest.id:
                participation = None
        if participation is not None and participation.virtual:
            users = chain([("-", make_contest_ranking_profile(contest, participation, problems))], users)
    return users, problems


def contest_ranking_ajax(request, contest, participation=None):
    contest, exists = _find_contest(request, contest)
    if not exists:
        return HttpResponseBadRequest("Invalid contest", content_type="text/plain")

    if not contest.can_see_full_scoreboard(request.user):
        raise Http404()

    users, problems = get_contest_ranking_list(request, contest, participation)
    return render(
        request,
        "contest/ranking-table.html",
        {
            "users": users,
            "problems": problems,
            "contest": contest,
            "has_rating": contest.ratings.exists(),
        },
    )


class ContestRankingBase(LoginRequiredMixin, ContestMixin, TitleMixin, DetailView):
    template_name = "contest/ranking.html"
    tab = None

    def get_title(self):
        raise NotImplementedError()

    def get_content_title(self):
        return self.object.name

    def get_ranking_list(self):
        raise NotImplementedError()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if not self.object.can_see_own_scoreboard(self.request.user):
            raise Http404()

        users, problems = self.get_ranking_list()
        context["users"] = users
        context["problems"] = problems
        context["tab"] = self.tab
        return context


class ContestRanking(ContestRankingBase):
    tab = "ranking"

    def get_title(self):
        return _("%s Rankings") % self.object.name

    def get_ranking_list(self):
        if not self.object.can_see_full_scoreboard(self.request.user):
            queryset = self.object.users.filter(user=self.request.profile, virtual=ContestParticipation.LIVE)
            return get_contest_ranking_list(
                self.request,
                self.object,
                ranking_list=partial(base_contest_ranking_list, queryset=queryset),
                ranker=lambda users, key: ((_("???"), user) for user in users),
            )

        return get_contest_ranking_list(self.request, self.object)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["has_rating"] = self.object.ratings.exists()
        return context


class ContestParticipationList(ContestRankingBase):
    tab = "participation"

    def get_title(self):
        if self.profile == self.request.profile:
            return _("Your participation in %(contest)s") % {"contest": self.object.name}
        return _("%(username)s's participation in %(contest)s") % {
            "username": self.profile.username,
            "contest": self.object.name,
        }

    def get_ranking_list(self):
        if not self.object.can_see_full_scoreboard(self.request.user) and self.profile != self.request.profile:
            raise Http404()

        queryset = self.object.users.filter(user=self.profile, virtual__gte=0).order_by("-virtual")
        live_link = format_html(
            '<a href="{2}#!{1}">{0}</a>',
            _("Live"),
            self.profile.username,
            reverse("contest_ranking", args=[self.object.key]),
        )

        return get_contest_ranking_list(
            self.request,
            self.object,
            show_current_virtual=False,
            ranking_list=partial(base_contest_ranking_list, queryset=queryset),
            ranker=lambda users, key: ((user.participation.virtual or live_link, user) for user in users),
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["has_rating"] = False
        context["now"] = timezone.now()
        context["rank_header"] = _("Participation")
        return context

    def get(self, request, *args, **kwargs):
        if "user" in kwargs:
            self.profile = get_object_or_404(Profile, user__username=kwargs["user"])
        else:
            self.profile = self.request.profile
        return super().get(request, *args, **kwargs)


class ContestParticipationDisqualify(ContestMixin, SingleObjectMixin, View):
    def get_object(self, queryset=None):
        contest = super().get_object(queryset)
        if not contest.is_editable_by(self.request.user):
            raise Http404()
        return contest

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        try:
            participation = self.object.users.get(pk=request.POST.get("participation"))
        except ObjectDoesNotExist:
            pass
        else:
            participation.set_disqualified(not participation.is_disqualified)
        return HttpResponseRedirect(reverse("contest_ranking", args=(self.object.key,)))


class ContestRankingImageView(ContestRankingBase):
    tab = "ranking"

    def get_title(self):
        return _("%s Ranking Image") % self.object.name

    def get_ranking_list(self):
        if not self.object.can_see_full_scoreboard(self.request.user):
            raise Http404()
        return get_contest_ranking_list(self.request, self.object, show_current_virtual=False)

    def _get_requested_page_number(self):
        raw_page = self.request.GET.get("page")
        if raw_page in (None, ""):
            return None
        try:
            page_number = int(raw_page)
        except (TypeError, ValueError):
            raise Http404()
        if page_number < 1:
            raise Http404()
        return page_number

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["users"] = list(context["users"])
        return context

    def render_to_response(self, context, **response_kwargs):
        users, problems = context["users"], context["problems"]
        total_pages = max((len(users) + RANKING_IMAGE_PAGE_SIZE - 1) // RANKING_IMAGE_PAGE_SIZE, 1)
        page = self._get_requested_page_number()
        if page is not None:
            if page > total_pages:
                raise Http404()
            response = HttpResponse(self._render_page(users, problems, page, total_pages), content_type="image/png")
            response["Content-Disposition"] = 'attachment; filename="%s_ranking_p%s.png"' % (self.object.key, page)
            return response

        archive_buffer = io.BytesIO()
        with zipfile.ZipFile(archive_buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for page in range(1, total_pages + 1):
                archive.writestr(
                    "%s_ranking_p%s.png" % (self.object.key, page),
                    self._render_page(users, problems, page, total_pages),
                )
        response = HttpResponse(archive_buffer.getvalue(), content_type="application/zip")
        response["Content-Disposition"] = 'attachment; filename="%s_ranking_images.zip"' % self.object.key
        return response

    def _render_page(self, users, problems, page, total_pages):
        contest = self.object
        start = (page - 1) * RANKING_IMAGE_PAGE_SIZE
        rows = [self._build_row(rank, user) for rank, user in users[start : start + RANKING_IMAGE_PAGE_SIZE]]
        panel_count = _ranking_image_panel_count(len(rows))
        per_panel = max((len(rows) + panel_count - 1) // panel_count, 1)
        image = draw_scoreboard(
            title=contest.name,
            subtitle=_("Contest ranking, %(date)s")
            % {"date": date_format(timezone.localtime(contest.start_time), "d/m/Y")},
            panels=[rows[i * per_panel : (i + 1) * per_panel] for i in range(panel_count)],
            problem_labels=[contest.get_label_for_problem(problem.order) for problem in problems],
            footer=get_current_site(self.request).domain,
            colors=get_active_theme().picture,
            page_label=_("Page %(page)s/%(total)s") % {"page": page, "total": total_pages} if total_pages > 1 else "",
        )
        buffer = io.BytesIO()
        image.save(buffer, format="PNG", optimize=True)
        return buffer.getvalue()

    def _build_row(self, rank, user):
        name = user.participation.user.name or user.username
        return {
            "rank": rank,
            "name": name,
            "username": user.username if name != user.username else "",
            "score": trimmed_float(user.points, self.object.points_precision),
            "time": nice_repr(timedelta(seconds=max(int(user.cumtime or 0), 0)), "noday"),
            "cells": [
                (cell["state"], str(cell["points"])) if cell.get("has_data") else None for cell in user.problem_cells
            ],
            "disqualified": user.participation.is_disqualified,
        }
