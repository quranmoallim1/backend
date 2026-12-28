import sys

from django.apps import AppConfig


class AcademyConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "academy"

    def ready(self):
        from django.conf import settings
        from django.core.signals import request_started
        from django.db.models.signals import post_delete, post_save

        from .db_router import (
            is_public_content_model,
            mark_content_db_unavailable,
            probe_content_db,
        )

        def mirror_to_content(sender, instance, using, **kwargs):
            """Keep the secondary public-content mirror in sync with primary writes."""
            if using != "default" or "content" not in settings.DATABASES or "migrate" in sys.argv:
                return
            if not is_public_content_model(sender) or kwargs.get("raw"):
                return
            try:
                instance.save(using="content")
            except Exception as exc:
                # The primary write already succeeded; the mirror can be rebuilt
                # with `manage.py sync_public_content_db`.
                mark_content_db_unavailable(exc)
                import logging
                logging.getLogger(__name__).warning(
                    "Failed to mirror %s (pk=%s) to content: %s",
                    sender._meta.label, instance.pk, exc,
                )

        def delete_from_content(sender, instance, using, **kwargs):
            if using != "default" or "content" not in settings.DATABASES or "migrate" in sys.argv:
                return
            if not is_public_content_model(sender):
                return
            try:
                sender.objects.using("content").filter(pk=instance.pk).delete()
            except Exception as exc:
                mark_content_db_unavailable(exc)
                import logging
                logging.getLogger(__name__).warning(
                    "Failed to delete %s (pk=%s) from content: %s",
                    sender._meta.label, instance.pk, exc,
                )

        post_save.connect(mirror_to_content, dispatch_uid="academy_mirror_public_content_save")
        post_delete.connect(delete_from_content, dispatch_uid="academy_mirror_public_content_delete")
        request_started.connect(probe_content_db, dispatch_uid="academy_probe_content_db")
