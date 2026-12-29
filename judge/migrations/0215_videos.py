import django.core.validators
import django.db.models.deletion
from django.db import migrations, models

import judge.models.video
import judge.utils.video


class Migration(migrations.Migration):
    dependencies = [
        ("judge", "0214_wiki_formulas"),
    ]

    operations = [
        migrations.CreateModel(
            name="Video",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=100, verbose_name="title")),
                (
                    "slug",
                    models.SlugField(
                        help_text="The end of the page's address. Leave it empty to make it from the title.",
                        unique=True,
                        verbose_name="slug",
                    ),
                ),
                (
                    "summary",
                    models.CharField(
                        help_text="One sentence for the list of videos.", max_length=200, verbose_name="summary"
                    ),
                ),
                (
                    "file",
                    models.FileField(
                        help_text="MP4 with H.264, at most 100 MB. Every phone and computer can play it.",
                        storage=judge.utils.video.get_video_storage,
                        upload_to=judge.utils.video.new_video_name,
                        validators=[
                            django.core.validators.FileExtensionValidator(
                                ["mp4"], "This file is not an MP4 video, or it is broken."
                            )
                        ],
                        verbose_name="video",
                    ),
                ),
                (
                    "poster",
                    models.ImageField(
                        blank=True,
                        help_text="It stands there until the video starts. Best 1280 x 720.",
                        storage=judge.utils.video.get_video_storage,
                        upload_to=judge.utils.video.new_video_name,
                        validators=[django.core.validators.FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
                        verbose_name="cover picture",
                    ),
                ),
                ("seconds", models.PositiveIntegerField(default=0, editable=False, verbose_name="length in seconds")),
                ("has_sound", models.BooleanField(default=False, editable=False, verbose_name="with sound")),
                (
                    "steps",
                    models.TextField(
                        blank=True,
                        help_text='What the video tells, one step in each line with its time in front, e.g. "0:05 The window starts on the left." Viewers can jump to a step, and those who cannot see the video read them.',
                        validators=[judge.models.video.check_steps],
                        verbose_name="steps",
                    ),
                ),
                ("order", models.PositiveIntegerField(default=0, verbose_name="order")),
                ("visible", models.BooleanField(default=True, verbose_name="public visibility")),
                (
                    "page",
                    models.ForeignKey(
                        blank=True,
                        help_text="The video also stands at the top of this page.",
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="videos",
                        to="judge.wikipage",
                        verbose_name="wiki page",
                    ),
                ),
                (
                    "problem",
                    models.ForeignKey(
                        blank=True,
                        help_text="For a video that tells how to solve this problem. It stands in the guide of the problem, and only those who may read the guide see it.",
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="videos",
                        to="judge.problem",
                        verbose_name="problem",
                    ),
                ),
            ],
            options={
                "verbose_name": "video",
                "verbose_name_plural": "videos",
                "ordering": ("order", "title"),
            },
        ),
    ]
