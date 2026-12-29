"""
What the admin pages add around the lists and forms that Django builds: the side menu and the overview on the first
page. Both only ever show what the person may open, by asking the same ModelAdmin that serves the list.
"""

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta

from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext

from judge.models import Contest, Judge, OrganizationRequest, PublicSolution, Submission, Ticket

ACTIVITY_DAYS = 7
CELLS_PER_DAY = 20

# The first model of an entry is the link itself, the others open below it. An empty tuple leaves a gap.
MENU = (
    (
        ("judge.Problem", _("Problem bank"), "fa-list-check"),
        ("judge.ProblemType", _("Problem types")),
        ("judge.ProblemGroup", _("Problem groups")),
        ("judge.ProblemClass", _("Problem classes")),
        ("judge.PublicSolution", _("Members' solutions")),
        ("judge.License", _("Licenses")),
        ("judge.LogDownloadTestCase", _("Test downloads")),
    ),
    (
        ("judge.Contest", _("Contests"), "fa-trophy"),
        ("judge.SampleContest", _("Contest templates")),
        ("judge.ContestParticipation", _("Participations")),
        ("judge.ContestSubmission", _("Contest submissions")),
        ("judge.ContestTag", _("Contest tags")),
        ("judge.ContestLevel", _("Contest levels")),
    ),
    (("judge.Submission", _("Submissions"), "fa-code"),),
    (
        ("judge.Judge", _("Judges"), "fa-server"),
        ("judge.Language", _("Languages")),
    ),
    (),
    (
        ("auth.User", _("Users"), "fa-user"),
        ("judge.Profile", _("Profiles")),
        ("auth.Group", _("Permission groups")),
        ("registration.RegistrationProfile", _("Account activations")),
        ("judge.Achievement", _("Achievements")),
        ("judge.SchoolYear", _("School years")),
    ),
    (
        ("judge.Organization", _("Organizations"), "fa-users"),
        ("judge.OrganizationRequest", _("Join requests")),
    ),
    (("judge.Ticket", _("Tickets"), "fa-life-ring"),),
    (),
    (
        ("judge.BlogPost", _("Posts"), "fa-newspaper"),
        ("judge.WikiPage", _("Wiki pages")),
        ("judge.Video", _("Videos")),
        ("judge.Comment", _("Comments")),
        ("judge.CommentLock", _("Comment locks")),
        ("flatpages.FlatPage", _("Static pages")),
        ("judge.NavigationBar", _("Navigation bar")),
    ),
    (
        ("judge.PathStage", _("The learning path"), "fa-graduation-cap"),
        ("judge.Curriculum", _("Curriculums")),
        ("judge.CourseModel", _("Courses")),
    ),
    (),
    (("judge.SiteTheme", _("Site theme"), "fa-palette"),),
    (("judge.DatabaseChange", _("Database"), "fa-database"),),
    (("judge.TelegramBackup", _("Backups by Telegram"), "fa-box-archive"),),
    (("judge.SiteCopy", _("Download the whole site"), "fa-file-zipper"),),
    (
        ("judge.MiscConfig", _("System settings"), "fa-gear"),
        ("sites.Site", _("Domains")),
        ("redirects.Redirect", _("Redirects")),
        ("admin.LogEntry", _("Admin log")),
        ("judge.Log", _("System log")),
        ("impersonate.ImpersonationLog", _("Impersonation log")),
        ("social_django.UserSocialAuth", _("Linked accounts")),
    ),
)
MODEL_NAMES = {model[0]: model[1] for entry in MENU for model in entry}
# Tables that a library keeps for itself. Nobody edits them by hand.
NOT_IN_MENU = ("social_django.Association", "social_django.Nonce")
# Lists that the quick find offers to search in.
SEARCHABLE = ("judge.Problem", "judge.Contest", "auth.User", "judge.Submission")

CREATE = (
    ("judge.Problem", _("Add a problem")),
    ("judge.Contest", _("Add a contest")),
    ("judge.BlogPost", _("Write a post")),
    ("auth.User", _("Add a user")),
)


@dataclass
class MenuItem:
    name: str
    url: str
    icon: str = ""
    current: bool = False
    # How many things in this list wait for someone, 0 shows nothing.
    waiting: int = 0
    children: list = field(default_factory=list)
    gap_before: bool = False
    searchable: bool = False

    @property
    def open(self):
        return self.current or any(child.current for child in self.children)

    @property
    def waiting_inside(self):
        """What a closed entry has to tell about the lists below it."""
        return self.waiting + sum(child.waiting for child in self.children)


def get_models(request):
    """The models the person may open, by label, as Django describes them on its own index page."""
    return {
        model["model"]._meta.label: model
        for app in admin.site.get_app_list(request)
        for model in app["models"]
        if model.get("admin_url")
    }


def _rows(request, model):
    return admin.site._registry[model].get_queryset(request)


# Things that wait for a decision: the model, the filter of its list, the same filter as a condition and the sentence.
WAITING = (
    (
        Submission,
        "status=IE",
        Q(status="IE"),
        lambda n: ngettext("%d submission the judge failed on", "%d submissions the judge failed on", n) % n,
    ),
    (
        Ticket,
        "is_open__exact=1",
        Q(is_open=True),
        lambda n: ngettext("%d open ticket", "%d open tickets", n) % n,
    ),
    (
        OrganizationRequest,
        "state__exact=P",
        Q(state="P"),
        lambda n: ngettext("%d request to join an organization", "%d requests to join an organization", n) % n,
    ),
    (
        PublicSolution,
        "approved__exact=0",
        Q(approved=False),
        lambda n: ngettext("%d solution to approve", "%d solutions to approve", n) % n,
    ),
)


def get_waiting(request, models=None):
    models = get_models(request) if models is None else models
    waiting = []
    for model, query, condition, describe in WAITING:
        entry = models.get(model._meta.label)
        count = _rows(request, model).filter(condition).count() if entry else 0
        if count:
            waiting.append(
                {
                    "label": model._meta.label,
                    "count": count,
                    "text": describe(count),
                    "url": f"{entry['admin_url']}?{query}",
                }
            )
    return waiting


def get_menu(request):
    models = get_models(request)
    waiting = {item["label"]: item["count"] for item in get_waiting(request, models)}
    menu, gap = [], False

    def make_item(model, name, icon=""):
        url = model["admin_url"]
        label = model["model"]._meta.label
        return MenuItem(
            name=name,
            url=url,
            icon=icon,
            current=request.path.startswith(url),
            waiting=waiting.get(label, 0),
            searchable=label in SEARCHABLE,
        )

    for entry in MENU:
        if not entry:
            gap = bool(menu)
            continue
        icon = entry[0][2]
        items = [make_item(models.pop(model[0]), model[1]) for model in entry if model[0] in models]
        if items:
            first = items[0]
            first.icon, first.children, first.gap_before = icon, items[1:], gap
            menu.append(first)
            gap = False

    rest = [make_item(model, model["name"]) for label, model in models.items() if label not in NOT_IN_MENU]
    if rest:
        menu.append(MenuItem(name=_("Other"), url=rest[0].url, icon="fa-ellipsis", children=rest, gap_before=True))
    return menu


def get_result_code(submission):
    """What the square of a submission says: its result, or its status as long as there is none."""
    if submission.status in Submission.IN_PROGRESS_GRADING_STATUS:
        return submission.status
    return submission.result or submission.status


def get_result_class(code):
    """The colour of a square, the same as for a test on the site."""
    if code in Submission.IN_PROGRESS_GRADING_STATUS:
        return "cell-running"
    return {"AC": "cell-ac", "WA": "cell-wa", "AB": "cell-skip", "SC": "cell-skip"}.get(code, "cell-err")


def _get_activity(request):
    """Submissions of the last days, a row for each day, newest day first."""
    today = timezone.localdate()
    days = [today - timedelta(days=n) for n in range(ACTIVITY_DAYS)]
    starts = [timezone.make_aware(datetime.combine(day, time.min)) for day in days]
    rows = _rows(request, Submission)
    within = [
        Q(date__gte=start) if index == 0 else Q(date__gte=start, date__lt=starts[index - 1])
        for index, start in enumerate(starts)
    ]
    counts = rows.filter(date__gte=starts[-1]).aggregate(
        **{f"total_{n}": Count("id", filter=condition, distinct=True) for n, condition in enumerate(within)},
        **{
            f"accepted_{n}": Count("id", filter=condition & Q(result="AC"), distinct=True)
            for n, condition in enumerate(within)
        },
    )
    activity = []
    for n, day in enumerate(days):
        total = counts[f"total_{n}"]
        cells = []
        if total:
            newest = (
                rows.filter(within[n])
                .defer(None)
                .select_related(None)
                .select_related("user__user", "problem")
                .only("date", "result", "status", "user__user__username", "problem__code", "problem__name")
                .order_by("-id")[:CELLS_PER_DAY]
            )
            for submission in newest:
                code = get_result_code(submission)
                cells.append(
                    {
                        "submission": submission,
                        "code": code,
                        "class": get_result_class(code),
                        "result": Submission.USER_DISPLAY_CODES.get(code, ""),
                    }
                )
        activity.append(
            {
                "day": day,
                "age": n,
                "total": total,
                "accepted": counts[f"accepted_{n}"],
                "cells": cells,
                "more": max(total - CELLS_PER_DAY, 0),
            }
        )
    return activity


def get_overview(request):
    models = get_models(request)
    now = timezone.now()
    overview = {
        "create": [
            {"name": name, "url": models[label]["add_url"]}
            for label, name in CREATE
            if label in models and models[label].get("add_url")
        ],
        "waiting": get_waiting(request, models),
    }

    if Judge._meta.label in models:
        overview["judges"] = list(Judge.objects.order_by("-online", "name"))
        overview["judges_online"] = sum(judge.online and not judge.is_blocked for judge in overview["judges"])
        overview["judges_url"] = models[Judge._meta.label]["admin_url"]
        overview["queue"] = Submission.objects.filter(status__in=Submission.IN_PROGRESS_GRADING_STATUS).count()

    if Submission._meta.label in models:
        overview["activity"] = _get_activity(request)
        overview["activity_total"] = sum(day["total"] for day in overview["activity"])
        overview["submissions_url"] = models[Submission._meta.label]["admin_url"]

    if Contest._meta.label in models:
        overview["contests"] = [
            {
                "contest": contest,
                "live": contest.start_time <= now,
                "url": reverse("admin:judge_contest_change", args=[contest.pk]),
            }
            for contest in _rows(request, Contest).filter(end_time__gt=now).order_by("start_time")[:5]
        ]
        overview["contests_url"] = models[Contest._meta.label]["admin_url"]

    if User._meta.label in models:
        users = _rows(request, User)
        overview["users"] = [
            {"user": user, "url": reverse("admin:auth_user_change", args=[user.pk])}
            for user in users.order_by("-date_joined")[:5]
        ]
        overview["users_total"] = users.count()
        overview["users_new"] = users.filter(date_joined__gte=now - timedelta(days=7)).count()
        overview["users_url"] = models[User._meta.label]["admin_url"]

    log = LogEntry.objects.select_related("user", "content_type").order_by("-action_time")
    if LogEntry._meta.label not in models:
        log = log.filter(user=request.user)
    overview["log"] = log[:6]
    return overview
