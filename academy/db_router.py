"""Route public, unauthenticated content reads to a secondary database.

The primary database (``default``, usually Neon) stays the single source of
truth for every write. The standalone content tables below are mirrored to
``content`` by ``post_save``/``post_delete`` signals and by
``manage.py sync_public_content_db``. None of these models have foreign keys,
so the mirror can live in a separate PostgreSQL database safely.
"""
import sys

from django.apps import apps

PUBLIC_CONTENT_MODEL_LABELS = frozenset({
    "academy.course",
    "academy.review",
    "academy.sitesettings",
    "academy.faq",
    "academy.slot",
    "academy.step",
    "academy.newsitem",
    "academy.page",
    "academy.landingpage",
})

_PUBLIC_CONTENT_MODEL_NAMES = frozenset(
    label.split(".", 1)[1] for label in PUBLIC_CONTENT_MODEL_LABELS
)


def is_public_content_model(model):
    return model._meta.label_lower in PUBLIC_CONTENT_MODEL_LABELS


def public_content_models():
    return [apps.get_model(label) for label in sorted(PUBLIC_CONTENT_MODEL_LABELS)]


class PublicContentRouter:
    """Serve mirrored public content from ``content``; write only to ``default``."""

    def db_for_read(self, model, **hints):
        # Data migrations must read the same database they are migrating.
        if "migrate" in sys.argv:
            return None
        if is_public_content_model(model):
            return "content"
        return None

    def db_for_write(self, model, **hints):
        return None

    def allow_relation(self, obj1, obj2, **hints):
        # Relations are stored on `default`, where every table exists (including
        # the mirrored copies), so cross-database object checks stay permissive.
        if is_public_content_model(type(obj1)) or is_public_content_model(type(obj2)):
            return True
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if db == "content":
            return model_name in _PUBLIC_CONTENT_MODEL_NAMES
        return True
