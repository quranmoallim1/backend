"""Vercel build step: migrate the hosted database, then collect static files.

Vercel also runs collectstatic automatically, but doing it here makes local
`python build.py` behave the same way. Locally (no hosted database, or with
NOORQURAN_DB_PATH set) migrations are skipped so a build never writes to a
throwaway SQLite file.
"""
import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.conf import settings  # noqa: E402
from django.core.management import execute_from_command_line  # noqa: E402


def _run_command(*args):
    """Run a management command with sys.argv matching the invoked subcommand.

    The router and mirror signals inspect sys.argv to keep data migrations on
    the primary database; build.py must reflect the real subcommand there.
    """
    previous = sys.argv[:]
    argv = ["manage.py", *args]
    try:
        sys.argv = argv
        execute_from_command_line(argv)
    finally:
        sys.argv = previous


def main():
    use_hosted_db = settings.ON_VERCEL and settings.DATABASE_URL and not settings.SQLITE_PATH
    if use_hosted_db:
        _run_command("migrate", "--noinput")
        if "content" in settings.DATABASES:
            # A quota-exhausted or temporarily unreachable secondary database must
            # not block the primary deployment; reads fall back to `default`.
            try:
                _run_command("sync_public_content_db")
            except Exception as exc:
                from academy.db_router import mark_content_db_unavailable

                mark_content_db_unavailable(exc)
                print("WARNING: public content mirror skipped: %s" % exc)
    _run_command("collectstatic", "--noinput")


if __name__ == "__main__":
    main()
