from itertools import groupby

from django.http import Http404
from django.shortcuts import render
from django.utils.translation import gettext as _

from judge.models import WikiPage
from judge.utils.learning_path import get_last_problem_id, get_next, get_path
from judge.views.video import get_pages_with_video


def learning_path(request):
    path = get_path(request.profile, with_hidden=request.user.has_perm("judge.change_pathstage"))
    last_id = get_last_problem_id(request.profile, path) if request.profile else None
    return render(
        request,
        "learning/home.html",
        {
            "title": _("The learning path"),
            "nav_tag": "learn",
            "meta_description": _("One topic after another: read a few pages, then solve problems from easy to hard."),
            "parts": [(part, list(steps)) for part, steps in groupby(path, key=lambda step: step.stage.part)],
            "solved": sum(step.solved for step in path),
            "total": sum(len(step.problems) for step in path),
            "next": get_next(path, last_id),
            "has_started": last_id is not None,
        },
    )


def learning_stage(request, slug):
    path = get_path(request.profile, with_hidden=request.user.has_perm("judge.change_pathstage"))
    place = next((place for place, step in enumerate(path) if step.stage.slug == slug), None)
    if place is None:
        raise Http404()
    step = path[place]
    return render(
        request,
        "learning/stage.html",
        {
            "title": step.stage.title,
            "nav_tag": "learn",
            "meta_description": step.stage.summary,
            "step": step,
            # First the pages that explain the topic, then the ones with formulas to look up
            "pages": sorted(
                step.stage.pages.filter(visible=True).defer("content"),
                key=lambda page: page.section == WikiPage.FORMULA,
            ),
            "pages_with_video": get_pages_with_video(request),
            "count": len(path),
            "before": path[place - 1] if place else None,
            "after": path[place + 1] if place + 1 < len(path) else None,
        },
    )
