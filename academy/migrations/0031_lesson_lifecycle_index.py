from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("academy", "0030_public_site_defaults"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="lesson",
            index=models.Index(fields=["status", "starts_at"],
                               name="academy_lesson_status_start"),
        ),
    ]
