"""Create and refresh the mirrored public-content database.

Run once after adding SECONDARY_DATABASE_URL (the Vercel build also runs this):
    python manage.py sync_public_content_db

Reads from the primary ``default`` database and writes to ``content``, preserving
primary keys. Idempotent: existing rows are updated, missing tables are created,
and ``--prune`` removes rows on ``content`` that no longer exist on ``default``.
"""
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connections

from academy.db_router import public_content_models


class Command(BaseCommand):
    help = "Create/refresh the secondary public-content database mirror."

    def add_arguments(self, parser):
        parser.add_argument(
            "--prune",
            action="store_true",
            help="Delete rows on content that no longer exist on default.",
        )

    def handle(self, *args, **options):
        if "content" not in settings.DATABASES:
            self.stdout.write(
                "SECONDARY_DATABASE_URL is not set; public content mirror skipped."
            )
            return

        dst = connections["content"]
        models = public_content_models()

        # Create only the standalone content tables on the secondary database.
        # Running full Django migrations there would also execute data
        # migrations against the primary database.
        with dst.schema_editor() as editor:
            existing = set(dst.introspection.table_names())
            for model in models:
                table = model._meta.db_table
                if table not in existing:
                    editor.create_model(model)
                    self.stdout.write("Created %s on content" % table)
                    continue
                # Keep up with new fields added by later Django migrations.
                columns = {
                    col.name for col in dst.introspection.get_table_description(
                        dst.cursor(), table
                    )
                }
                for field in model._meta.fields:
                    if field.column not in columns:
                        editor.add_field(model, field)
                        self.stdout.write(
                            "Added %s.%s on content" % (table, field.column)
                        )

        for model in models:
            source = model.objects.using("default").all().order_by("pk")
            pks = []
            count = 0
            for obj in source.iterator(chunk_size=500):
                pks.append(obj.pk)
                obj.save(using="content")
                count += 1
            deleted = 0
            if options["prune"]:
                deleted, _ = (
                    model.objects.using("content").exclude(pk__in=pks).delete()
                )
            self.stdout.write(
                "  %s: %d mirrored%s"
                % (model._meta.label, count, ", %d pruned" % deleted if options["prune"] else "")
            )
        self.stdout.write(self.style.SUCCESS("Public content mirror is up to date."))
