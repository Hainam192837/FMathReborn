from django.http import Http404
from django.shortcuts import render
from django.utils.translation import gettext as _

from judge.models import Video


def get_videos(request):
    return Video.objects.for_visitor(request.user, request.in_contest)


def get_pages_with_video(request):
    """The ids of the wiki pages that have one."""
    return set(get_videos(request).exclude(page=None).values_list("page", flat=True))


def in_groups(videos):
    """[(name, [video, ...]), ...]: the algorithms by the topics of the wiki, then the problems, no empty group."""
    topics, problems = {}, []
    for video in videos:
        if video.problem_id:
            problems.append(video)
        else:
            topics.setdefault(video.page.topic if video.page else "", []).append(video)
    without_topic = topics.pop("", [])
    groups = (
        *topics.items(),
        (_("Other") if topics else _("Algorithms"), without_topic),
        (_("Hard problems"), problems),
    )
    return [(name, own) for name, own in groups if own]


def video_list(request):
    return render(
        request,
        "video/list.html",
        {
            "title": _("Videos"),
            "nav_tag": "wiki",
            "meta_description": _(
                "Short films that show, step by step, how algorithms run and hard problems are solved."
            ),
            "groups": in_groups(get_videos(request).select_related("page").defer("page__content")),
        },
    )


def video_page(request, slug):
    videos = get_videos(request).select_related("page", "problem").defer("page__content")
    in_order = [video for _name, own in in_groups(videos) for video in own]
    place = next((place for place, video in enumerate(in_order) if video.slug == slug), None)
    if place is None:
        raise Http404()
    video = in_order[place]
    return render(
        request,
        "video/page.html",
        {
            "title": video.title,
            "nav_tag": "wiki",
            "meta_description": video.summary,
            "og_image": video.poster.url if video.poster else None,
            "video": video,
            "page": video.page if video.page and video.page.visible else None,
            "before": in_order[place - 1] if place else None,
            "after": in_order[place + 1] if place + 1 < len(in_order) else None,
        },
    )
