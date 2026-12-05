from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("academy", "0023_default_package_slots"),
    ]

    operations = [
        migrations.AddField(
            model_name="course",
            name="tagline",
            field=models.CharField(blank=True, default="", max_length=160),
        ),
        migrations.AddField(
            model_name="course",
            name="overview",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="course",
            name="outcomes",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="course",
            name="meta_title",
            field=models.CharField(blank=True, default="", max_length=70),
        ),
        migrations.AddField(
            model_name="course",
            name="meta_description",
            field=models.CharField(blank=True, default="", max_length=160),
        ),
    ]
