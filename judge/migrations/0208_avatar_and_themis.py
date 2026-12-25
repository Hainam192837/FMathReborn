from django.db import migrations, models

import judge.utils.avatar

DESCRIPTION = (
    "Compile options, the same as in Themis: "
    "`g++ -std=c++14 -pipe -O2 -s -static -lm -x c++ -Wl,-z,stack-size=66060288`"
)


def add_themis(apps, schema_editor):
    """The judge has C++ Themis since long, the site only has to offer it, wherever C++14 may be used."""
    Language = apps.get_model("judge", "Language")
    model = Language.objects.filter(key="CPP14").first()
    if model is None:
        # A new site: the language comes with the fixtures
        return
    themis, created = Language.objects.get_or_create(
        key="CPPTHEMIS",
        defaults={
            "name": "C++ Themis",
            "short_name": "C++ Themis",
            "common_name": "C++",
            "ace": model.ace,
            "pygments": model.pygments,
            "extension": "cpp",
            "template": model.template,
            "description": DESCRIPTION,
        },
    )
    if created:
        themis.problem_set.add(*model.problem_set.all())


class Migration(migrations.Migration):
    dependencies = [
        ("judge", "0207_telegrambackup"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="avatar",
            field=models.ImageField(
                blank=True,
                default="",
                editable=False,
                storage=judge.utils.avatar.get_avatar_storage,
                upload_to=judge.utils.avatar.new_avatar_name,
                verbose_name="avatar",
            ),
        ),
        migrations.RunPython(add_themis, migrations.RunPython.noop),
    ]
