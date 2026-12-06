from django.db import migrations, models


DEFAULT_PAGES = [
    (
        "terms",
        "Terms & Conditions",
        "Quran Moallim provides live online Quran tutoring.\n\n"
        "Classes are 1-on-1 or small groups at mutually agreed times. "
        "Reschedule at least 6 hours ahead from your portal.\n\n"
        "Parents/students join with their Room ID; sharing it with outsiders is not allowed.\n\n"
        "Teachers follow the provided curriculum (Qaida, Nazra, Hifz, Tajweed) "
        "and update progress after each class.\n\n"
        "Respectful behavior is required from everyone; misconduct may end admission without refund.\n\n"
        "Certificates are issued only after course completion verified by the teacher.",
    ),
    (
        "privacy",
        "Privacy Policy",
        "We store only what the academy needs: names, contact details, admissions, payments, progress and messages.\n\n"
        "Passwords are stored as salted hashes; sessions expire after 30 days.\n\n"
        "We never sell personal data. Live classes are not recorded by us.\n\n"
        "Parents may ask admin to correct or delete their family's data via Messages or WhatsApp.",
    ),
    (
        "refund",
        "Fee & Refund Policy",
        "Monthly fee is due in advance; invoices appear in your portal with due dates.\n\n"
        "3-day free trial for new students. Admission fee is non-refundable once classes start.\n\n"
        "100% refund if no class is delivered within 7 days of payment; proportional refund if the academy cancels a month.\n\n"
        "Missed classes without notice are not refunded but one makeup class per month is offered.",
    ),
]


def seed_default_pages(apps, schema_editor):
    Page = apps.get_model("academy", "Page")
    for slug, title, body in DEFAULT_PAGES:
        page, created = Page.objects.get_or_create(
            slug=slug,
            defaults={"title": title, "body": body, "custom": False},
        )
        if not created and not page.custom and not page.body:
            page.title = title
            page.body = body
            page.save(update_fields=["title", "body"])


class Migration(migrations.Migration):

    dependencies = [
        ("academy", "0026_landingpage_keywords_alter_landingpage_body"),
    ]

    operations = [
        migrations.AlterField(
            model_name="page",
            name="slug",
            field=models.SlugField(max_length=80, unique=True),
        ),
        migrations.RunPython(seed_default_pages, migrations.RunPython.noop),
    ]
