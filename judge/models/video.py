import re

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from judge.models.problem import Problem, Solution
from judge.models.wiki import WikiPage
from judge.utils.video import get_video_storage, new_video_name, read_mp4

__all__ = ["Video"]

STEP = re.compile(r"(\d{1,3}):([0-5]\d)\s+(\S.*)")


def as_time(seconds):
    return f"{seconds // 60}:{seconds % 60:02}"


def check_steps(text):
    for number, line in enumerate(text.splitlines(), 1):
        if line.strip() and not STEP.fullmatch(line.strip()):
            raise ValidationError(
                gettext('Line %(number)s does not start with a time like "0:05".') % {"number": number}
            )


class VideoQuerySet(models.QuerySet):
    def for_visitor(self, user, in_contest=False):
        """A video about a problem tells how to solve it, so only those who may read the guide see it."""
        if in_contest:
            return self.filter(problem=None).for_visitor(user)
        if user.has_perm("judge.change_video"):
            return self
        guides = Solution.objects.filter(
            is_public=True, publish_on__lt=timezone.now(), problem__in=Problem.get_visible_problems(user)
        )
        return self.filter(Q(problem=None) | Q(problem__in=guides.values("problem")), visible=True)


class Video(models.Model):
    """A film that explains an algorithm, shown in a page of the wiki, or a problem, shown in its guide."""

    title = models.CharField(_("title"), max_length=100)
    slug = models.SlugField(
        _("slug"), unique=True, help_text=_("The end of the page's address. Leave it empty to make it from the title.")
    )
    summary = models.CharField(_("summary"), max_length=200, help_text=_("One sentence for the list of videos."))
    file = models.FileField(
        _("video"),
        storage=get_video_storage,
        upload_to=new_video_name,
        validators=[FileExtensionValidator(["mp4"], _("This file is not an MP4 video, or it is broken."))],
        help_text=_("MP4 with H.264, at most 100 MB. Every phone and computer can play it."),
    )
    poster = models.ImageField(
        _("cover picture"),
        storage=get_video_storage,
        upload_to=new_video_name,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
        blank=True,
        help_text=_("It stands there until the video starts. Best 1280 x 720."),
    )
    seconds = models.PositiveIntegerField(_("length in seconds"), default=0, editable=False)
    has_sound = models.BooleanField(_("with sound"), default=False, editable=False)
    steps = models.TextField(
        _("steps"),
        validators=[check_steps],
        blank=True,
        help_text=_(
            'What the video tells, one step in each line with its time in front, e.g. "0:05 The window starts on the'
            ' left." Viewers can jump to a step, and those who cannot see the video read them.'
        ),
    )
    page = models.ForeignKey(
        WikiPage,
        verbose_name=_("wiki page"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="videos",
        help_text=_("The video also stands at the top of this page."),
    )
    problem = models.ForeignKey(
        Problem,
        verbose_name=_("problem"),
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="videos",
        help_text=_(
            "For a video that tells how to solve this problem. It stands in the guide of the problem, and only those"
            " who may read the guide see it."
        ),
    )
    order = models.PositiveIntegerField(_("order"), default=0)
    visible = models.BooleanField(_("public visibility"), default=True)

    objects = VideoQuerySet.as_manager()

    class Meta:
        ordering = ("order", "title")
        verbose_name = _("video")
        verbose_name_plural = _("videos")

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("video", args=[self.slug])

    def clean(self):
        # Only a file that has just been sent, and that its validator let through
        if self.file and not self.file._committed and self.file.name.lower().endswith(".mp4"):
            try:
                seconds, self.has_sound = read_mp4(self.file)
                self.seconds = int(seconds)
            except ValidationError as error:
                raise ValidationError({"file": error}) from None

    @property
    def length(self):
        return as_time(self.seconds)

    def get_steps(self):
        """[(second, "0:05", what happens), ...]"""
        found = [match for match in (STEP.fullmatch(line.strip()) for line in self.steps.splitlines()) if match]
        times = [(int(match[1]) * 60 + int(match[2]), match[3]) for match in found]
        return [(second, as_time(second), text) for second, text in times]
