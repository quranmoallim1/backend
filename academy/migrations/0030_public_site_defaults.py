"""Clear repository placeholder contact details and refresh the default brand.

New installs seed SiteSettings with empty contact fields and the current brand.
This migration also updates an existing singleton row: it clears the old fake
WhatsApp numbers and replaces the previous "Noor-E-Quran" default brand, while
leaving any real values untouched.
"""

from django.db import migrations, models


PLACEHOLDER_NUMBERS = {"923000000000", "923001234567"}
OLD_BRAND = "Noor-E-Quran"
NEW_BRAND = "Quran Moallim"


def _digits(value):
    return "".join(ch for ch in str(value or "") if ch.isdigit())


def clear_public_placeholders(apps, schema_editor):
    SiteSettings = apps.get_model("academy", "SiteSettings")
    for settings in SiteSettings.objects.all():
        changed = []
        if _digits(settings.whatsapp) in PLACEHOLDER_NUMBERS:
            settings.whatsapp = ""
            changed.append("whatsapp")
        if _digits(settings.display_phone) in PLACEHOLDER_NUMBERS:
            settings.display_phone = ""
            changed.append("display_phone")
        if (settings.brand or "").strip() == OLD_BRAND:
            settings.brand = NEW_BRAND
            changed.append("brand")
        if changed:
            settings.save(update_fields=changed)


class Migration(migrations.Migration):

    dependencies = [
        ("academy", "0029_landingpage_custom_css"),
    ]

    operations = [
        migrations.AlterField(
            model_name="sitesettings",
            name="whatsapp",
            field=models.CharField(default="", max_length=30),
        ),
        migrations.AlterField(
            model_name="sitesettings",
            name="display_phone",
            field=models.CharField(default="", max_length=30),
        ),
        migrations.AlterField(
            model_name="sitesettings",
            name="brand",
            field=models.CharField(default="Quran Moallim", max_length=60),
        ),
        migrations.RunPython(clear_public_placeholders, migrations.RunPython.noop),
    ]
