"""Give fixed packages a startable default timetable.

Packages created before time-slot editing existed could have no
``PackageSlot`` rows. Selecting such a package produced a class request that
could never be scheduled, leaving students unable to start classes after
registration. Seed a simple Mon/Wed/Fri 17:00 timetable for any package that
still has no active slots. Admin can edit these later from Packages.
"""
from django.db import migrations

WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DEFAULT_WEEKDAYS = (0, 2, 4)  # Mon, Wed, Fri
DEFAULT_TIME = "17:00"


def seed_default_slots(apps, schema_editor):
    Package = apps.get_model("academy", "Package")
    PackageSlot = apps.get_model("academy", "PackageSlot")
    for pkg in Package.objects.all().iterator():
        if PackageSlot.objects.filter(package=pkg, active=True).exists():
            continue
        try:
            dur = int(pkg.duration_min or 30)
        except (TypeError, ValueError):
            dur = 30
        for i, weekday in enumerate(DEFAULT_WEEKDAYS):
            PackageSlot.objects.create(
                package=pkg,
                teacher=None,
                teacher_name="",
                label="%s %s" % (WEEKDAY_NAMES[weekday], DEFAULT_TIME),
                weekday=weekday,
                start_time=DEFAULT_TIME,
                duration_min=dur,
                active=True,
                order=i,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("academy", "0022_course_image_url"),
    ]

    operations = [
        migrations.RunPython(seed_default_slots, migrations.RunPython.noop),
    ]
