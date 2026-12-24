from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("judge", "0205_alter_metadata_id"),
    ]

    operations = [
        migrations.CreateModel(
            name="SiteTheme",
            fields=[],
            options={
                "verbose_name": "site theme",
                "verbose_name_plural": "site themes",
                "proxy": True,
                "default_permissions": ("change",),
                "indexes": [],
                "constraints": [],
            },
            bases=("judge.miscconfig",),
        ),
    ]
