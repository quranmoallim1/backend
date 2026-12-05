from django.db import migrations, models


SEED_PAGES = [
    ("online-quran-classes-for-kids", "Online Quran classes for kids"),
    ("online-quran-classes-for-adults", "Quran classes for adults"),
    ("online-quran-tajweed-classes", "Learn Quran with Tajweed"),
    ("online-hifz-classes", "Online Hifz classes"),
    ("female-quran-teacher", "Female Quran teacher online"),
    ("quran-classes-usa", "Quran classes in USA"),
    ("quran-classes-uk", "Quran classes in UK"),
    ("quran-classes-canada", "Quran classes in Canada"),
    ("quran-classes-australia", "Quran classes in Australia"),
]


def seed_landing_pages(apps, schema_editor):
    LandingPage = apps.get_model("academy", "LandingPage")
    for index, (slug, title) in enumerate(SEED_PAGES, start=1):
        LandingPage.objects.get_or_create(
            slug=slug,
            defaults={"title": title, "order": index, "active": True},
        )


def unseed_landing_pages(apps, schema_editor):
    # Intentionally keep content if the migration is reversed: staff may have
    # written text by then, and losing it would be destructive.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("academy", "0024_course_page_fields"),
    ]

    operations = [
        migrations.CreateModel(
            name="LandingPage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("slug", models.SlugField(max_length=80, unique=True)),
                ("title", models.CharField(max_length=160)),
                ("tagline", models.CharField(blank=True, default="", max_length=200)),
                ("body", models.TextField(
                    blank=True, default="",
                    help_text="Blank line = new paragraph. '## ' starts a heading. '- ' starts a bullet.",
                )),
                ("meta_title", models.CharField(blank=True, default="", max_length=70)),
                ("meta_description", models.CharField(blank=True, default="", max_length=160)),
                ("image_url", models.TextField(blank=True, default="")),
                ("active", models.BooleanField(default=True)),
                ("order", models.PositiveIntegerField(default=0)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "ordering": ["order", "slug"],
            },
        ),
        migrations.RunPython(seed_landing_pages, unseed_landing_pages),
    ]
