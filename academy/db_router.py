"""Route public, unauthenticated content reads to a secondary database.

The primary database (``default``, usually Neon) stays the single source of
truth for every write. The standalone content tables below are mirrored to
``content`` by ``post_save``/``post_delete`` signals and by
``manage.py sync_public_content_db``. None of these models have foreign keys,
so the mirror can live in a separate PostgreSQL database safely.
"""
import logging
import sys

from django.apps import apps
from django.core.cache import caches

logger = logging.getLogger(__name__)

CONTENT_HEALTH_CACHE_KEY = "academy:content_db_unavailable"
CONTENT_HEALTH_COOLDOWN = 300  # seconds before retrying a failed secondary DB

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


def mark_content_db_unavailable(reason=""):
    """Pause secondary reads briefly so a quota/downtime does not take down the site."""
    try:
        caches["default"].set(
            CONTENT_HEALTH_CACHE_KEY,
            str(reason)[:200] or "unavailable",
            CONTENT_HEALTH_COOLDOWN,
        )
    except Exception:
        pass


def clear_content_db_unavailable():
    try:
        caches["default"].delete(CONTENT_HEALTH_CACHE_KEY)
    except Exception:
        pass


def is_content_db_unavailable():
    try:
        return bool(caches["default"].get(CONTENT_HEALTH_CACHE_KEY))
    except Exception:
        return False


def probe_content_db(**kwargs):
    """Throttled health check for the secondary database (wired to request_started)."""
    from django.conf import settings
    from django.db import connections

    if "content" not in settings.DATABASES or "migrate" in sys.argv:
        return
    if is_content_db_unavailable():
        return
    try:
        with connections["content"].cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception as exc:
        mark_content_db_unavailable(exc)
        logger.warning("Secondary content database unavailable; using primary: %s", exc)


class PublicContentRouter:
    """Serve mirrored public content from ``content``; write only to ``default``."""

    def db_for_read(self, model, **hints):
        # Data migrations must read the same database they are migrating.
        if "migrate" in sys.argv:
            return None
        if is_public_content_model(model) and not is_content_db_unavailable():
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
