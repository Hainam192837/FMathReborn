from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("judge", "0213_learning_path_and_homework"),
    ]

    operations = [
        migrations.AlterField(
            model_name="wikipage",
            name="section",
            field=models.CharField(
                choices=[
                    ("algorithm", "Algorithms"),
                    ("formula", "Formulas to remember"),
                    ("tip", "Tips"),
                    ("function", "Functions to remember"),
                ],
                default="algorithm",
                max_length=10,
                verbose_name="section",
            ),
        ),
    ]
