"""Draws a page of a contest scoreboard as a picture to share, in the colours of the site's theme."""

import os
import unicodedata
from functools import lru_cache

from django.conf import settings
from django.utils.translation import gettext as _
from PIL import Image, ImageDraw, ImageFont

MARGIN = 88
GRID_STEP = 72
ROW_HEIGHT = 92
CELL_WIDTH = 84
CELL_HEIGHT = 56
NAME_LEFT = 104
NAME_WIDTH = 560
SCORE_WIDTH = 150
TIME_WIDTH = 190
# More problems than this do not fit next to the names.
MAX_PROBLEM_COLUMNS = 8

# The web fonts are split into the same three files, see resources/fonts.css.
FONT_SUBSETS = (
    (
        "mona-sans-vietnamese.woff2",
        ((0x102, 0x103), (0x110, 0x111), (0x128, 0x129), (0x168, 0x169), (0x1A0, 0x1A1), (0x1AF, 0x1B0))
        + ((0x1EA0, 0x1EF9), (0x20AB, 0x20AB)),
    ),
    ("mona-sans-latin.woff2", ((0x20, 0xFF), (0x2000, 0x206F), (0x2212, 0x2212))),
    ("mona-sans-latin-ext.woff2", ((0x100, 0x2BA), (0x1E00, 0x1E9F))),
)
FALLBACK_FONTS = (
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)


@lru_cache(maxsize=64)
def _load_font(name, size, weight, width):
    if name is None:
        for path in FALLBACK_FONTS:
            if os.path.exists(path):
                return ImageFont.truetype(path, size)
        return ImageFont.load_default(size)
    try:
        font = ImageFont.truetype(os.path.join(settings.RESOURCES, "fonts", name), size)
        font.set_variation_by_axes([width, weight])
        return font
    except OSError:
        # FreeType was built without WOFF2 support.
        return _load_font(None, size, weight, width)


@lru_cache(maxsize=1024)
def _fallback_has(char):
    font = _load_font(None, 32, 600, 100)
    return char.isspace() or bytes(font.getmask(char)) != bytes(font.getmask("\uffff"))


class Type:
    """One text style. Picks the right font file for every character, as the browser does."""

    def __init__(self, size, weight=600, width=100):
        self.size, self.weight, self.width = size, weight, width

    def _runs(self, text):
        runs = []
        for char in unicodedata.normalize("NFC", str(text)):
            code = ord(char)
            name = next((n for n, ranges in FONT_SUBSETS if any(a <= code <= b for a, b in ranges)), None)
            if name is None and not _fallback_has(char):
                continue  # An emoji, most likely: leave it out instead of drawing an empty box.
            if runs and runs[-1][0] == name:
                runs[-1][1] += char
            else:
                runs.append([name, char])
        return [(_load_font(name, self.size, self.weight, self.width), part) for name, part in runs]

    def measure(self, text):
        return sum(font.getlength(part) for font, part in self._runs(text))

    def draw(self, draw, x, baseline, text, fill, align="left"):
        if align != "left":
            x -= self.measure(text) / (1 if align == "right" else 2)
        for font, part in self._runs(text):
            draw.text((x, baseline), part, font=font, fill=fill, anchor="ls")
            x += font.getlength(part)

    def fit(self, text, max_width):
        text = str(text)
        if self.measure(text) <= max_width:
            return text
        while text and self.measure(text + "…") > max_width:
            text = text[:-1]
        return text.rstrip() + "…"

    def wrap(self, text, max_width, max_lines):
        lines = [""]
        for word in str(text).split():
            candidate = (lines[-1] + " " + word).strip()
            if self.measure(candidate) <= max_width or not lines[-1]:
                lines[-1] = candidate
            else:
                lines.append(word)
        if len(lines) > max_lines:
            lines = lines[: max_lines - 1] + [" ".join(lines[max_lines - 1 :])]
        return [self.fit(line, max_width) for line in lines]


def draw_scoreboard(title, subtitle, panels, problem_labels, footer, colors, page_label=""):
    """
    ``panels`` is a list of row lists. A row is a dict with ``rank``, ``name``, ``username`` (empty when it would only
    repeat the name), ``score``, ``time``, ``cells`` (one ``(state, points)`` or None per problem) and ``disqualified``.
    ``colors`` is the BoardPalette of a theme.
    """
    wide = len(panels) > 1
    problem_labels = problem_labels if not wide and len(problem_labels) <= MAX_PROBLEM_COLUMNS else []
    table_width = NAME_LEFT + NAME_WIDTH + 28 + len(problem_labels) * CELL_WIDTH + SCORE_WIDTH + TIME_WIDTH
    canvas_width = 2200 if wide else max(1600, table_width + 2 * MARGIN)

    title_type = Type(88 if len(title) <= 40 else 68, 800, colors.title_width)
    title_lines = title_type.wrap(title, canvas_width - 2 * MARGIN - 300, 2)
    title_leading = round(title_type.size * 1.12)
    table_top = MARGIN + title_type.size + title_leading * (len(title_lines) - 1) + 60 + 96
    row_count = max(max((len(rows) for rows in panels), default=0), 1)
    height = table_top + 52 + row_count * ROW_HEIGHT + 64 + MARGIN

    image = Image.new("RGB", (canvas_width, height), colors.background)
    draw = ImageDraw.Draw(image)
    if colors.grid:
        for x in range(GRID_STEP, canvas_width, GRID_STEP):
            draw.line((x, 0, x, height), fill=colors.grid)
        for y in range(GRID_STEP, height, GRID_STEP):
            draw.line((0, y, canvas_width, y), fill=colors.grid)

    baseline = MARGIN + round(title_type.size * 0.78)
    for line in title_lines:
        title_type.draw(draw, MARGIN, baseline, line, colors.text)
        baseline += title_leading
    Type(34, 500).draw(draw, MARGIN, baseline - title_leading + 60, subtitle, colors.text_secondary)

    brand = Type(40, 800, colors.title_width)
    brand_x = canvas_width - MARGIN - brand.measure(settings.SITE_NAME)
    brand.draw(draw, brand_x, MARGIN + 46, settings.SITE_NAME, colors.text)
    logo_path = os.path.join(settings.RESOURCES, "icons", "logo-mark.webp")
    if os.path.exists(logo_path):
        logo = Image.open(logo_path).convert("RGBA")
        logo.thumbnail((68, 68), Image.LANCZOS)
        image.paste(logo, (round(brand_x) - logo.width - 18, MARGIN + 32 - logo.height // 2), logo)

    gap = 72
    panel_width = (canvas_width - 2 * MARGIN - gap * (len(panels) - 1)) // max(len(panels), 1)
    for index, rows in enumerate(panels):
        left = MARGIN + index * (panel_width + gap)
        _draw_panel(draw, left, table_top, left + panel_width, rows, problem_labels, colors)

    small = Type(28, 500)
    small.draw(draw, MARGIN, height - MARGIN + 20, footer, colors.text_muted)
    small.draw(draw, canvas_width - MARGIN, height - MARGIN + 20, page_label, colors.text_muted, "right")
    return image


def _draw_panel(draw, left, top, right, rows, problem_labels, colors):
    head = Type(26, 600)
    name_type, username_type = Type(38, 700, 105), Type(25, 500)
    rank_type, score_type, time_type = Type(34, 700), Type(40, 800), Type(30, 500)

    time_right = right
    score_right = time_right - TIME_WIDTH
    cells_right = score_right - SCORE_WIDTH
    cells_left = cells_right - len(problem_labels) * CELL_WIDTH
    name_left = left + NAME_LEFT
    name_width = (cells_left if problem_labels else score_right - 130) - name_left - 28

    head_line = top + 14
    head.draw(draw, left, head_line - 22, _("Place"), colors.text_muted)
    head.draw(draw, name_left, head_line - 22, _("Contestant"), colors.text_muted)
    for column, label in enumerate(problem_labels):
        head.draw(draw, cells_left + (column + 0.5) * CELL_WIDTH, head_line - 22, label, colors.text_muted, "center")
    head.draw(draw, score_right, head_line - 22, _("Score"), colors.text_muted, "right")
    head.draw(draw, time_right, head_line - 22, _("Time"), colors.text_muted, "right")
    draw.line((left, head_line, right, head_line), fill=colors.line_strong, width=2)

    for index, row in enumerate(rows):
        y = head_line + index * ROW_HEIGHT
        middle = y + ROW_HEIGHT // 2
        muted = row["disqualified"]

        box = (left, middle - 28, left + 64, middle + 28)
        medal = not muted and str(row["rank"]) in ("1", "2", "3")
        fill, outline = (colors.medal, colors.medal) if medal else (colors.background, colors.line_strong)
        draw.rounded_rectangle(box, 10, fill=fill, outline=outline, width=2)
        rank_type.draw(draw, left + 32, middle + 12, row["rank"], colors.on_medal if medal else colors.text, "center")

        name = name_type.fit(row["name"], name_width)
        if row["username"]:
            name_type.draw(draw, name_left, middle, name, colors.text_muted if muted else colors.text)
            username = username_type.fit(row["username"], name_width)
            username_type.draw(draw, name_left, middle + 29, username, colors.text_muted)
        else:
            name_type.draw(draw, name_left, middle + 13, name, colors.text_muted if muted else colors.text)

        if muted:
            head.draw(draw, time_right, middle + 9, _("Disqualified"), colors.danger, "right")
        else:
            for column, cell in enumerate(row["cells"][: len(problem_labels)]):
                if cell:
                    _draw_cell(draw, cells_left + (column + 0.5) * CELL_WIDTH, middle, *cell, colors)
            score_type.draw(draw, score_right, middle + 14, row["score"], colors.text, "right")
            time_type.draw(draw, time_right, middle + 11, row["time"], colors.text_secondary, "right")
        draw.line((left, y + ROW_HEIGHT, right, y + ROW_HEIGHT), fill=colors.line)


def _draw_cell(draw, center, middle, state, points, colors):
    box = (center - CELL_WIDTH / 2 + 5, middle - CELL_HEIGHT / 2, center + CELL_WIDTH / 2 - 5, middle + CELL_HEIGHT / 2)
    states = {"full-score": colors.success, "partial-score": colors.warning, "failed-score": colors.danger}
    color = states.get(state.replace("pretest-", ""), colors.line_strong)
    filled = color == colors.success
    draw.rounded_rectangle(box, 10, fill=color if filled else colors.background, outline=color, width=2)
    style = Type(28 if len(points) <= 3 else 22, 700)
    style.draw(draw, center, middle + 10, points, colors.on_success if filled else color, "center")
