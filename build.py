"""Vercel build step: migrate the hosted database, then collect static files.

Vercel also runs collectstatic automatically, but doing it here makes local
`python build.py` behave the same way. Locally (no hosted database, or with
NOORQURAN_DB_PATH set) migrations are skipped so a build never writes to a
throwaway SQLite file.
"""
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.conf import settings  # noqa: E402
from django.core.management import execute_from_command_line  # noqa: E402


def main():
    use_hosted_db = settings.ON_VERCEL and settings.DATABASE_URL and not settings.SQLITE_PATH
    if use_hosted_db:
        execute_from_command_line(["manage.py", "migrate", "--noinput"])
        if "content" in settings.DATABASES:
            execute_from_command_line(["manage.py", "sync_public_content_db"])
    execute_from_command_line(["manage.py", "collectstatic", "--noinput"])


if __name__ == "__main__":
    main()
