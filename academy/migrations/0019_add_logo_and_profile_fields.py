# Django migrations generated for logo and profile image fields
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("academy", "0018_sitesettings_home_sections_and_more"),
    ]

    operations = [
        # --- SiteSettings logo fields ---
        migrations.AddField(
            model_name="sitesettings",
            name="logo_light_with_text_url",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="sitesettings",
            name="logo_dark_with_text_url",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="sitesettings",
            name="favicon_url",
            field=models.TextField(blank=True, default=""),
        ),
        # --- User profile image fields ---
        migrations.AddField(
            model_name="user",
            name="profile_image_url",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="user",
            name="profile_image_visible",
            field=models.BooleanField(default=True),
        ),
    ]