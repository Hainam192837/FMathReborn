"""What a program needs from a statement besides the page itself: working links and the examples as plain text."""

import hashlib
import re

from django.core.cache import cache
from lxml import html

from judge.jinja2.markdown import markdown

INPUT_LABELS = {"input", "dữ liệu vào", "đầu vào", "dữ liệu nhập", "nhập", "vào", "stdin", "inp"}
OUTPUT_LABELS = {"output", "dữ liệu ra", "đầu ra", "kết quả", "kết quả ra", "xuất", "ra", "stdout", "out"}
# Words around the label: "Sample Input 1", "Ví dụ 2 - Dữ liệu vào:"
NOISE = re.compile(r"\b(ví dụ|vd|sample|example|mẫu|test|bộ|file|tệp|chuẩn|standard|for)\b|[^\w\s]|\d", re.IGNORECASE)
LONGEST_LABEL = 48


def _label_kind(text):
    text = " ".join(text.split())
    if not text or len(text) > LONGEST_LABEL:
        return None
    text = " ".join(NOISE.sub(" ", text.lower()).split())
    if text in INPUT_LABELS:
        return "input"
    if text in OUTPUT_LABELS:
        return "output"
    return None


def _text_of(element):
    """The text as it looks on the page: <br> starts a new line."""
    for line_break in element.iter("br"):
        line_break.tail = "\n" + (line_break.tail or "")
    lines = [line.rstrip() for line in element.text_content().replace("\r", "").replace("\xa0", " ").split("\n")]
    text = "\n".join(lines).strip("\n")
    return text + "\n" if text else ""


def _table_samples(table):
    rows = [row.xpath("./th|./td") for row in table.iter("tr")]
    if len(rows) < 2:
        return []
    kinds = [_label_kind(cell.text_content()) for cell in rows[0]]
    if "input" not in kinds or "output" not in kinds:
        return []
    first, second = kinds.index("input"), kinds.index("output")
    return [
        {"input": _text_of(row[first]), "output": _text_of(row[second])}
        for row in rows[1:]
        if len(row) > max(first, second)
    ]


def _block_samples(root):
    """Pairs of code blocks, told apart by the short text in front of each: "Input", "Kết quả"..."""
    blocks, label = [], None
    for element in root.iter():
        if element.tag == "pre":
            blocks.append((label, _text_of(element)))
            label = None
        elif isinstance(element.tag, str) and element.tag in ("p", "h1", "h2", "h3", "h4", "h5", "h6", "strong", "b"):
            kind = _label_kind(element.text_content())
            if kind:
                label = kind

    samples, waiting = [], None
    for kind, text in blocks:
        if kind == "input":
            waiting = text
        elif kind == "output" and waiting is not None:
            samples.append({"input": waiting, "output": text})
            waiting = None
    return samples


def render_statement(text, style, base_url):
    """
    Returns the Markdown text as a page with absolute links, and its examples as [{"input": ..., "output": ...}].
    Remembered for a day, because a whole class opens the same problem within a minute.
    """
    source = "\0".join((style, base_url, text))
    key = "client-statement:" + hashlib.sha256(source.encode()).hexdigest()
    return cache.get_or_set(key, lambda: read_statement(str(markdown(text, style)), base_url), 86400)


def read_statement(statement_html, base_url):
    if not statement_html.strip():
        return "", []
    root = html.fragment_fromstring(statement_html, create_parent="div")
    root.make_links_absolute(base_url, resolve_base_href=False)
    page = html.tostring(root, encoding="unicode")

    samples = []
    for table in root.iter("table"):
        samples.extend(_table_samples(table))
    return page, samples or _block_samples(root)
