from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("judge", "0208_avatar_and_themis"),
    ]

    operations = [
        migrations.CreateModel(
            name="WikiPage",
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
                    "section",
                    models.CharField(
                        choices=[("algorithm", "Algorithms"), ("tip", "Tips"), ("function", "Functions to remember")],
                        default="algorithm",
                        max_length=10,
                        verbose_name="section",
                    ),
                ),
                (
                    "topic",
                    models.CharField(
                        blank=True,
                        help_text="Pages of a section with the same topic stand together, in the order of their numbers.",
                        max_length=50,
                        verbose_name="topic",
                    ),
                ),
                ("order", models.PositiveIntegerField(default=0, verbose_name="order")),
                ("visible", models.BooleanField(default=True, verbose_name="public visibility")),
                (
                    "summary",
                    models.CharField(
                        help_text="One sentence for the list of pages.", max_length=200, verbose_name="summary"
                    ),
                ),
                (
                    "keywords",
                    models.CharField(
                        blank=True,
                        help_text='Words the search also finds the page by, e.g. "bfs".',
                        max_length=200,
                        verbose_name="other names",
                    ),
                ),
                ("content", models.TextField(verbose_name="content")),
                ("updated_on", models.DateTimeField(auto_now=True, verbose_name="last change")),
                (
                    "problems",
                    models.ManyToManyField(blank=True, to="judge.problem", verbose_name="problems to practise on"),
                ),
            ],
            options={
                "verbose_name": "wiki page",
                "verbose_name_plural": "wiki pages",
                "ordering": ("order", "title"),
            },
        ),
    ]
