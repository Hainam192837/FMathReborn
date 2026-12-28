import logging
import re
import threading

import markdown as md
from bleach.css_sanitizer import CSSSanitizer
from bleach.sanitizer import Cleaner
from django.conf import settings
from django.utils.html import strip_tags
from lxml import html
from lxml.etree import ParserError, XMLSyntaxError
from markupsafe import Markup

from judge.jinja2 import registry
from judge.jinja2.markdown.bleach_whitelist import all_styles, mathml_attrs, mathml_tags
from judge.jinja2.markdown.lazy_load import lazy_load as lazy_load_processor
from judge.utils.camo import client as camo_client

logger = logging.getLogger("judge.html")

NOFOLLOW_WHITELIST = settings.NOFOLLOW_EXCLUDED


# What the Markdown extensions themselves write: formulas, highlighted code, emoji and footnotes. "unveil" is from
# lazy_load(), which has already run by then.
EXTENSION_CLASS = re.compile(
    r"arithmatex|highlight|linenos|unveil|language-[\w+-]+|\w*emoji\w*|footnote[a-z-]*|[a-z][a-z0-9]{0,2}"
)
EXTENSION_ID = re.compile(r"fn(ref)?\d*:.+")


def is_from_extension(tag, name, value):
    """
    Whether an attribute that every tag may have was not made up by the writer. With the classes of the site itself
    somebody could lay a link over the whole page.
    """
    if name == "class":
        return all(EXTENSION_CLASS.fullmatch(part) for part in value.split())
    return name == "id" and EXTENSION_ID.fullmatch(value) is not None


class CleanerCache(threading.local):
    """A cleaner keeps its state in itself while it works. Shared by threads, it mixes their pages."""

    def __init__(self):
        self.by_name = {}


cleaner_cache = CleanerCache()


def get_cleaner(name, params):
    if name in cleaner_cache.by_name:
        return cleaner_cache.by_name[name]

    params = (params or {}).copy()

    allowed_styles = all_styles if params.pop("styles", False) is True else []
    params["css_sanitizer"] = CSSSanitizer(allowed_css_properties=allowed_styles)

    if not params.pop("own_classes", True):
        params["attributes"] = {**params["attributes"], "*": is_from_extension}

    if params.pop("mathml", False):
        params["tags"] = params.get("tags", []) + mathml_tags
        params["attributes"] = params.get("attributes", {}).copy()
        params["attributes"].update(mathml_attrs)

    cleaner = cleaner_cache.by_name[name] = Cleaner(**params)
    return cleaner


def fragments_to_tree(fragment):
    tree = html.Element("div")
    try:
        parsed = html.fragments_fromstring(fragment, parser=html.HTMLParser(recover=True))
    except (XMLSyntaxError, ParserError) as e:
        if fragment and (not isinstance(e, ParserError) or e.args[0] != "Document is empty"):
            logger.exception("Failed to parse HTML string")
        return tree

    if parsed and isinstance(parsed[0], str):
        tree.text = parsed[0]
        parsed = parsed[1:]
    tree.extend(parsed)
    return tree


def fragment_tree_to_str(tree):
    return html.tostring(tree, encoding="unicode")[len("<div>") : -len("</div>")]


@registry.filter
def markdown(value, style, math_engine=None, lazy_load=False):
    styles = settings.MARKDOWN_STYLES.get(style, settings.MARKDOWN_DEFAULT_STYLE)
    bleach_params = styles.get("bleach", {})

    post_processors = []
    if styles.get("use_camo", False) and camo_client is not None:
        post_processors.append(camo_client.update_tree)
    if lazy_load:
        post_processors.append(lazy_load_processor)

    result = md.markdown(
        value, extensions=settings.MARKDOWN_EXTENSIONS, extension_configs=settings.MARKDOWN_EXTENSIONS_CONFIG
    )

    if post_processors:
        tree = fragments_to_tree(result)
        for processor in post_processors:
            processor(tree)
        result = fragment_tree_to_str(tree)
    if bleach_params:
        result = get_cleaner(style, bleach_params).clean(result)
    return Markup(result)


# A comment in highlighted code: what stands before it on its line, the blanks between them, and the comment
COMMENT = re.compile(r'^(.*?)(<span class="w"> *</span>| *)<span class="c1">(.*)</span>\n', re.M)


def _comment(match):
    code, blanks = strip_tags(match[1]), strip_tags(match[2])
    start = len(code) - len(code.lstrip()) + 2 if code.strip() else len(blanks)
    blanks = f'<span class="blanks">{blanks}</span>'
    return f'{match[1]}<span class="c1" style="--start:{start}ch">{blanks}{match[3]}\n</span>'


@registry.filter
def comments_under_code(value):
    """
    A phone has no room for a comment beside the code, so there it goes on a line of its own (see main.css). That needs
    three things: blanks before it that can be hidden, its line break inside of it, and how far to the right it starts.
    """
    return Markup(COMMENT.sub(_comment, str(value)))


@registry.filter
def without_code(value):
    """The page without its blocks of code, and without the folds that hold one."""
    tree = fragments_to_tree(str(value))
    for block in tree.xpath(".//details[.//pre] | .//pre | .//*[contains(@class, 'highlight')]"):
        if block.getparent() is not None:
            block.drop_tree()
    return Markup(fragment_tree_to_str(tree))
