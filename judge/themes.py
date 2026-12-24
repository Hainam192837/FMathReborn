"""
The looks the site can wear.

One of them is active for every visitor. Staff choose it in the admin page (judge/admin/theme.py) and the choice is
stored in MiscConfig. The colours and shapes themselves are in resources/themes/<slug>.css. This module only holds
what the server has to know about them.
"""

from dataclasses import dataclass

from django.utils.translation import gettext_lazy as _

CONFIG_KEY = "site_theme"
PREVIEW_SESSION_KEY = "site_theme_preview"
CHANGE_PERMISSION = "judge.change_sitetheme"

MONA_SANS = ("mona-sans-latin.woff2", "mona-sans-vietnamese.woff2")


@dataclass(frozen=True)
class BoardPalette:
    """Colours of the scoreboard picture that people download and share."""

    background: str
    line: str
    line_strong: str
    text: str
    text_secondary: str
    text_muted: str
    medal: str
    on_medal: str
    success: str
    on_success: str
    warning: str
    danger: str
    # Colour of the square grid behind the table, None for a plain background.
    grid: str = None
    # Width of the title letters, in percent of the normal width.
    title_width: int = 100


@dataclass(frozen=True)
class MailPalette:
    """Colours of the emails, which cannot use the stylesheet."""

    header: str
    on_header: str
    button: str
    on_button: str
    link: str


@dataclass(frozen=True)
class Theme:
    slug: str
    name: str
    description: str
    # Colour of the browser's own toolbar in light and in dark mode.
    toolbar: tuple
    picture: BoardPalette
    mail: MailPalette
    # Font files to fetch before the stylesheet is read.
    fonts: tuple = MONA_SANS
    # Parts that keep the dark colours when the visitor picked the light mode: bar, hero, footer, auth.
    dark_parts: frozenset = frozenset()
    # Uses the shapes in resources/themes/modern.css.
    modern: bool = True

    @property
    def css_class(self):
        return "modern" if self.modern else ""

    def scope(self, part):
        """The class that switches a part of the page to the dark colours."""
        return "dark" if part in self.dark_parts else ""


THEMES = (
    Theme(
        slug="cobalt",
        name=_("Cobalt"),
        description=_("A big cobalt panel, white cards and a floating menu. Bright and round."),
        toolbar=("#eef1fa", "#090d1f"),
        fonts=(
            "be-vietnam-pro-latin-400.woff2",
            "be-vietnam-pro-vietnamese-400.woff2",
            "be-vietnam-pro-latin-800.woff2",
            "be-vietnam-pro-vietnamese-800.woff2",
        ),
        dark_parts=frozenset({"hero", "footer", "auth"}),
        mail=MailPalette("#1f3bff", "#ffffff", "#1f3bff", "#ffffff", "#1f3bff"),
        picture=BoardPalette(
            background="#1c36eb",
            line="#3f56f2",
            line_strong="#8494ff",
            text="#ffffff",
            text_secondary="#dfe4ff",
            text_muted="#c3ccff",
            medal="#c9ff3d",
            on_medal="#0a1033",
            success="#c9ff3d",
            on_success="#0a1033",
            warning="#ffd76a",
            danger="#ffc2cc",
        ),
    ),
    Theme(
        slug="mono",
        name=_("Mono"),
        description=_("Pure black and white. The only colour on a page is the result of a submission."),
        toolbar=("#ffffff", "#000000"),
        dark_parts=frozenset({"auth"}),
        mail=MailPalette("#000000", "#ffffff", "#000000", "#ffffff", "#000000"),
        picture=BoardPalette(
            background="#000000",
            line="#262626",
            line_strong="#4a4a4a",
            text="#ffffff",
            text_secondary="#c4c4c4",
            text_muted="#949494",
            medal="#ffffff",
            on_medal="#000000",
            success="#34d17b",
            on_success="#000000",
            warning="#ffb224",
            danger="#ff6b6b",
        ),
    ),
    Theme(
        slug="glass",
        name=_("Frosted glass"),
        description=_("Translucent cards over a soft sky, round test cells and light letters."),
        toolbar=("#dcecf4", "#07131d"),
        fonts=("lexend-latin.woff2", "lexend-vietnamese.woff2"),
        mail=MailPalette("#0b5f6b", "#ffffff", "#0b5f6b", "#ffffff", "#0b5f6b"),
        picture=BoardPalette(
            background="#07202b",
            line="#17394a",
            line_strong="#3d6b80",
            text="#eefaff",
            text_secondary="#c2dbe5",
            text_muted="#94b3c0",
            medal="#7de3ea",
            on_medal="#04222b",
            success="#6fe3b0",
            on_success="#04222b",
            warning="#ffc078",
            danger="#ff9c9c",
        ),
    ),
    Theme(
        slug="pop",
        name=_("Colour blocks"),
        description=_("Thick outlines, hard shadows and loud colours. Playful, good for a younger crowd."),
        toolbar=("#ffd84a", "#1b1530"),
        fonts=("bricolage-grotesque-latin.woff2", "bricolage-grotesque-vietnamese.woff2"),
        mail=MailPalette("#ffd84a", "#1a1230", "#1a1230", "#ffffff", "#5326d6"),
        picture=BoardPalette(
            background="#ffd84a",
            line="#d9b22c",
            line_strong="#1a1230",
            text="#1a1230",
            text_secondary="#3d3352",
            text_muted="#584d63",
            medal="#1a1230",
            on_medal="#ffd84a",
            success="#0c6b3c",
            on_success="#ffffff",
            warning="#8a4300",
            danger="#b3152f",
        ),
    ),
    Theme(
        slug="finish",
        name=_("Finish line"),
        description=_("Asphalt, signal yellow and a chequered flag. Tight, heavy letters for people who race."),
        toolbar=("#14171c", "#14171c"),
        dark_parts=frozenset({"bar", "hero", "footer", "auth"}),
        mail=MailPalette("#14171c", "#ffd60a", "#ffd60a", "#14171c", "#14171c"),
        picture=BoardPalette(
            background="#14171c",
            line="#2a2f38",
            line_strong="#565e6b",
            text="#ffffff",
            text_secondary="#cdd2da",
            text_muted="#9aa2af",
            medal="#ffd60a",
            on_medal="#14171c",
            success="#3ddc84",
            on_success="#0b140f",
            warning="#ffa94d",
            danger="#ff7d74",
            title_width=78,
        ),
    ),
    Theme(
        slug="chalkboard",
        name=_("Chalkboard"),
        description=_("The earlier look: chalk on a green board, or violet ink on squared paper in light mode."),
        toolbar=("#17352b", "#17352b"),
        dark_parts=frozenset({"bar", "hero", "footer", "auth"}),
        modern=False,
        mail=MailPalette("#17352b", "#ffffff", "#5a2ca5", "#ffffff", "#5a2ca5"),
        picture=BoardPalette(
            background="#17352b",
            grid="#1c3c31",
            line="#2f5647",
            line_strong="#437161",
            text="#f1f5ec",
            text_secondary="#c9d7cc",
            text_muted="#a3b9ab",
            medal="#f2cf63",
            on_medal="#12291f",
            success="#7ce0a4",
            on_success="#12291f",
            warning="#ffb969",
            danger="#ff9d90",
            title_width=115,
        ),
    ),
)
THEMES_BY_SLUG = {theme.slug: theme for theme in THEMES}
DEFAULT_THEME = THEMES_BY_SLUG["cobalt"]


def get_active_theme():
    """The theme every visitor sees. Never cached, so that a new choice reaches all server processes at once."""
    from judge.models import MiscConfig

    slug = MiscConfig.objects.filter(key=CONFIG_KEY).values_list("value", flat=True).first()
    return THEMES_BY_SLUG.get(slug, DEFAULT_THEME)


def get_previewed_theme(request):
    """The theme this one person is trying out, None for everybody else."""
    user = getattr(request, "user", None)
    if user is None or not user.is_staff or not hasattr(request, "session"):
        return None
    theme = THEMES_BY_SLUG.get(request.session.get(PREVIEW_SESSION_KEY))
    return theme if theme and user.has_perm(CHANGE_PERMISSION) else None
