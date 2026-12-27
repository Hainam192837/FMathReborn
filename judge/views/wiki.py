import hashlib
import re
from itertools import groupby

from django.core.cache import cache
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils.html import strip_tags
from django.utils.text import slugify
from django.utils.translation import gettext as _
from unidecode import unidecode

from judge.jinja2.markdown import fragment_tree_to_str, fragments_to_tree, markdown
from judge.models import Problem, WikiPage
from judge.utils.problems import user_completed_ids

# A comment in highlighted code: what stands before it on its line, the blanks between them, and the comment
COMMENT = re.compile(r'^(.*?)(<span class="w"> *</span>| *)<span class="c1">(.*)</span>\n', re.M)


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


def _comment(match):
    """
    A phone has no room for a comment beside the code, so there it goes on a line of its own (see main.css). That needs
    three things: blanks before it that can be hidden, its line break inside of it, and how far to the right it starts.
    """
    code, blanks = strip_tags(match[1]), strip_tags(match[2])
    start = len(code) - len(code.lstrip()) + 2 if code.strip() else len(blanks)
    blanks = f'<span class="blanks">{blanks}</span>'
    return f'{match[1]}<span class="c1" style="--start:{start}ch">{blanks}{match[3]}\n</span>'


def _read_page(content):
    tree = fragments_to_tree(COMMENT.sub(_comment, str(markdown(content, "wiki"))))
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
    return render(
        request,
        "wiki/home.html",
        {
            "title": "Wiki",
            "nav_tag": "wiki",
            "meta_description": _("Algorithms, tips and functions to remember, with code that has been run."),
            "sections": in_sections(visible_pages(request.user).defer("content")),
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
            "problems": problems.values_list("id", "code", "name"),
            "completed_problem_ids": user_completed_ids(request.profile) if request.profile else (),
            "before": in_order[place - 1] if place else None,
            "after": in_order[place + 1] if place + 1 < len(in_order) else None,
        },
    )
