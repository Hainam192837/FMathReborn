from django.db import migrations, models

import judge.utils.encrypted


class Migration(migrations.Migration):
    dependencies = [
        ("judge", "0210_databasechange"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="is_totp_enabled",
            field=models.BooleanField(default=False, editable=False, verbose_name="two-factor login"),
        ),
        migrations.AddField(
            model_name="profile",
            name="totp_key",
            field=judge.utils.encrypted.EncryptedTextField(editable=False, null=True),
        ),
        migrations.AddField(
            model_name="profile",
            name="scratch_codes",
            field=judge.utils.encrypted.EncryptedTextField(editable=False, null=True),
        ),
        migrations.AddField(
            model_name="profile",
            name="last_totp_timecode",
            field=models.IntegerField(default=0, editable=False),
        ),
    ]
