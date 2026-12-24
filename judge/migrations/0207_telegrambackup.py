import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("judge", "0206_sitetheme"),
    ]

    operations = [
        migrations.CreateModel(
            name="TelegramBackup",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "bot_token",
                    models.CharField(
                        blank=True,
                        max_length=100,
                        validators=[
                            django.core.validators.RegexValidator(
                                "^\\d+:[A-Za-z0-9_-]{30,}$",
                                "This is not a bot token. A token is a number, a colon and about 35 letters and digits.",
                            )
                        ],
                        verbose_name="bot token",
                    ),
                ),
                (
                    "chat_id",
                    models.CharField(
                        blank=True,
                        max_length=40,
                        validators=[
                            django.core.validators.RegexValidator(
                                "^(-?\\d+|@\\w{4,})$", "This is not the number of a chat."
                            )
                        ],
                        verbose_name="chat that gets the file",
                    ),
                ),
                (
                    "zip_password",
                    models.CharField(
                        blank=True,
                        max_length=100,
                        validators=[
                            django.core.validators.MinLengthValidator(10),
                            django.core.validators.RegexValidator(
                                "^[!-~]*$", "Use only letters without accents, digits and symbols, and no spaces."
                            ),
                        ],
                        verbose_name="password of the zip file",
                    ),
                ),
                ("enabled", models.BooleanField(default=False, verbose_name="send every night")),
                ("tried_on", models.DateTimeField(editable=False, null=True)),
                ("sent_on", models.DateTimeField(editable=False, null=True)),
                ("problem", models.TextField(blank=True, editable=False)),
            ],
            options={
                "verbose_name": "backup by Telegram",
                "verbose_name_plural": "backups by Telegram",
                "default_permissions": (),
            },
        ),
    ]
