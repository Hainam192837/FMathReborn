import hashlib
from itertools import groupby

from django.core.cache import cache
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils.text import slugify
from django.utils.translation import gettext as _
from unidecode import unidecode

from judge.jinja2.markdown import comments_under_code, fragment_tree_to_str, fragments_to_tree, markdown
from judge.models import Problem, WikiPage
from judge.utils.problems import user_completed_ids
from judge.views.video import get_pages_with_video, get_videos


def visible_pages(user):
    pages = WikiPage.objects.all()
    return pages if user.has_perm("judge.change_wikipage") else pages.filter(visible=True)


def in_sections(pages):
    """[(name of the section, [(topic, [page, ...]), ...]), ...], without the empty sections."""
    pages = list(pages)
    result = []
    for section, name in WikiPage.SECTIONS:
        own = [page for page in pages if page.section == section]
        # A topic stands where its first page does
        topics = {topic: place for place, topic in reversed(list(enumerate(page.topic for page in own)))}
        own.sort(key=lambda page: topics[page.topic])
        if own:
            result.append((section, name, [(topic, list(group)) for topic, group in groupby(own, lambda p: p.topic)]))
    return result


def read_page(page):
    """The page as HTML and its headings, each with an anchor."""
    key = "wiki-2:" + hashlib.sha256(page.content.encode()).hexdigest()
    return cache.get_or_set(key, lambda: _read_page(page.content), 86400)


def _read_page(content):
    tree = fragments_to_tree(comments_under_code(markdown(content, "wiki")))
    headings, taken = [], set()
    for heading in tree.iter("h2"):
        text = heading.text_content().strip()
        name = anchor = slugify(unidecode(text)) or "muc"
        count = 1
        while anchor in taken:
            count += 1
            anchor = f"{name}-{count}"
        taken.add(anchor)
        heading.set("id", anchor)
        headings.append((anchor, text))
    return fragment_tree_to_str(tree), headings


def wiki(request):
    videos = get_videos(request)
    return render(
        request,
        "wiki/home.html",
        {
            "title": "Wiki",
            "nav_tag": "wiki",
            "meta_description": _("Algorithms, formulas, tips and functions to remember, with code that has been run."),
            "sections": in_sections(visible_pages(request.user).defer("content")),
            "videos": videos[:4],
            "count_videos": videos.count(),
            "pages_with_video": get_pages_with_video(request),
        },
    )


def wiki_page(request, slug):
    pages = visible_pages(request.user)
    page = get_object_or_404(pages, slug=slug)
    html, headings = read_page(page)
    in_order = [
        other
        for section, name, topics in in_sections(pages.filter(section=page.section).defer("content"))
        for topic, own in topics
        for other in own
    ]
    place = in_order.index(page)
    problems = Problem.get_visible_problems(request.user).filter(Q(wikipage=page)).order_by("points", "name")
    return render(
        request,
        "wiki/page.html",
        {
            "title": page.title,
            "nav_tag": "wiki",
            "meta_description": page.summary,
            "page": page,
            "html": html,
            "headings": headings,
            "videos": get_videos(request).filter(page=page),
            "problems": problems.values_list("id", "code", "name"),
            "completed_problem_ids": user_completed_ids(request.profile) if request.profile else (),
            "stages": page.stages.filter(visible=True),
            "before": in_order[place - 1] if place else None,
            "after": in_order[place + 1] if place + 1 < len(in_order) else None,
        },
    )
