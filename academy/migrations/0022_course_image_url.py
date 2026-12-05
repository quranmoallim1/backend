from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("academy", "0021_remove_sitesettings_logo_light_url"),
    ]

    operations = [
        migrations.AddField(
            model_name="course",
            name="image_url",
            field=models.TextField(blank=True, default=""),
        ),
    ]
