"""Django settings for the NoorQuran Academy backend.

Local:  no env vars needed — SQLite file next to manage.py + in-memory channels.
Vercel: set DATABASE_URL (Postgres) and REDIS_URL (shared channel layer).
No Docker is required in either case.
"""
import os
import sys
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path):
    """Load simple KEY=VALUE pairs from .env without overriding real env vars."""
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key.startswith("export "):
            key = key[7:].strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


# Local development convenience. Vercel uses dashboard environment variables,
# and .env is excluded from deployments by .gitignore/.vercelignore.
_load_dotenv(BASE_DIR / ".env")

ON_VERCEL = os.environ.get("VERCEL") == "1"

# `manage.py test` must never phone home. Local .env files usually contain the
# production DATABASE_URL/REDIS_URL, and using them makes the suite slow and
# creates throwaway databases on the provider. Set NOORQURAN_TEST_HOSTED=1
# only when you deliberately want to test against the hosted services.
TESTING = "test" in sys.argv or os.environ.get("NOORQURAN_TESTING") == "1"
USE_HOSTED_SERVICES_IN_TESTS = os.environ.get("NOORQURAN_TEST_HOSTED") == "1"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-secret-key")
DEBUG = os.environ.get("DJANGO_DEBUG", "0" if ON_VERCEL else "1") == "1"

# Deployed Vercel backend. Django expects a bare hostname here — no scheme or
# trailing slash. Derived origin is used for CSRF below. Vercel exposes the
# current deployment host as VERCEL_URL, so a newly imported project works
# without editing this file.
def _vercel_host(value):
    value = (value or "").strip()
    if "://" in value:
        value = value.split("://", 1)[1]
    return value.rstrip("/")

VERCEL_HOST_SUFFIX = ".vercel.app"
BACKEND_HOST = _vercel_host(
    os.environ.get("VERCEL_PROJECT_PRODUCTION_URL")
    or os.environ.get("VERCEL_URL")
) or "noorquran-flame.vercel.app"
BACKEND_ORIGIN = "https://" + BACKEND_HOST

# Vercel preview deployments get a new hostname per build (the hash changes).
# The wildcard covers all of them; the exact host below is the current preview.
PREVIEW_HOST = _vercel_host(os.environ.get("VERCEL_URL")) or "noorquran-l9t5x1uz2-muhammad-safdars-projects.vercel.app"
PREVIEW_ORIGIN = "https://" + PREVIEW_HOST

_default_hosts = ".vercel.app" if ON_VERCEL else "*"
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", _default_hosts).split(",")]
for _host in (VERCEL_HOST_SUFFIX, BACKEND_HOST, PREVIEW_HOST):
    if _host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_host)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",
    "channels",
    "academy",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"  # Vercel prefers ASGI (needed for WebSockets)

# --- Database -------------------------------------------------------------
# Read the first non-empty value from the environment. Vercel's Postgres
# integration exposes several names, so fall back if DATABASE_URL was not set
# on this particular project.
def _first_env(*names):
    for name in names:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return ""


def _parse_db_url(url):
    parsed = dj_database_url.parse(url, conn_max_age=60, conn_health_checks=True)
    # Neon/Prisma/Supabase URLs add provider query flags (`pgbouncer=true`,
    # `supa=base-pooler.x`) that psycopg2 rejects as connection keywords.
    options = parsed.get("OPTIONS", {})
    libpq_options = {
        "sslmode", "sslrootcert", "sslcert", "sslkey", "sslpassword",
        "sslcompression", "connect_timeout", "application_name", "options",
        "target_session_attrs", "channel_binding", "gssencmode", "krbsrvname",
        "service", "passfile", "keepalives", "keepalives_idle",
        "keepalives_interval", "keepalives_count", "tcp_user_timeout",
        "client_encoding", "replication", "fallback_application_name",
    }
    for key in list(options):
        if key not in libpq_options:
            options.pop(key, None)
    if parsed["ENGINE"] == "django.db.backends.postgresql":
        parsed.setdefault("OPTIONS", {}).setdefault("sslmode", "require")
    return parsed


DATABASE_URL = _first_env(
    "DATABASE_URL",
    "POSTGRES_URL",
    "POSTGRES_PRISMA_URL",
)

# Local-only escape hatch: force a SQLite file even when DATABASE_URL is set.
# Vercel must always use the hosted database because its filesystem is ephemeral.
SQLITE_PATH = (
    "" if ON_VERCEL else os.environ.get("NOORQURAN_DB_PATH", "").strip()
)
if TESTING and not ON_VERCEL and not USE_HOSTED_SERVICES_IN_TESTS:
    SQLITE_PATH = SQLITE_PATH or str(BASE_DIR / "db.sqlite3")

if SQLITE_PATH:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": SQLITE_PATH,
        }
    }
elif DATABASE_URL:
    # Most managed providers require TLS. Respect an sslmode already present
    # in the URL (e.g. verify-full) instead of overriding it.
    DATABASES = {"default": _parse_db_url(DATABASE_URL)}
elif ON_VERCEL:
    # Vercel's filesystem is read-only, so silently falling back to SQLite
    # produces a confusing "unable to open database file" at runtime.
    raise ImproperlyConfigured(
        "No database URL is configured. Add DATABASE_URL to the Vercel "
        "project's environment variables and redeploy."
    )
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": str(BASE_DIR / "db.sqlite3"),
        }
    }

# --- Secondary database for public/content reads ---------------------------
# Point SECONDARY_DATABASE_URL at a second PostgreSQL provider (for example a
# Supabase free project or a second Neon project). Standalone public-content
# tables (SiteSettings, Course, Faq, Review, Page, LandingPage, ...) are
# mirrored there so anonymous homepage/sitemap/landing-page reads no longer
# consume the primary Neon quota. All writes stay on `default` (single source
# of truth). If the variable is unset, Django uses only `default` as before.
CONTENT_DATABASE_URL = _first_env(
    "SECONDARY_DATABASE_URL",
    "CONTENT_DATABASE_URL",
    "PUBLIC_DATABASE_URL",
)
if CONTENT_DATABASE_URL and (not TESTING or USE_HOSTED_SERVICES_IN_TESTS) and "content" not in DATABASES:
    DATABASES["content"] = _parse_db_url(CONTENT_DATABASE_URL)
    DATABASE_ROUTERS = ["academy.db_router.PublicContentRouter"]


AUTH_USER_MODEL = "academy.User"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 6}},
]

# --- Realtime -------------------------------------------------------------
# Local: in-process, no Redis server. Vercel/multi-instance: hosted Redis so
# room/chat messages reach every function instance.
REDIS_URL = os.environ.get("REDIS_URL", "")
USE_REDIS = bool(REDIS_URL) and (
    not TESTING or USE_HOSTED_SERVICES_IN_TESTS
)
if USE_REDIS:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {"hosts": [REDIS_URL]},
        }
    }
else:
    CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}

# DRF throttles use the default cache. With Redis it is shared by every
# function instance; without it (local dev) LocMemCache is sufficient.
if USE_REDIS:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }
else:
    CACHES = {
        "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}
    }

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "review": "5/hour",
        "reset_request": "5/hour",
        "reset_confirm": "10/hour",
        "teacher_apply": "3/hour",
        "signup": "5/hour",
        "login": "10/hour",
        "child_add": "10/hour",
    },
}

# --- Password reset email -------------------------------------------------
# Brevo free tier: HTTPS API + one verified sender address, no domain needed.
# Set all three in Vercel (never commit the API key).
BREVO_API_KEY = os.environ.get("BREVO_API_KEY", "")
BREVO_SENDER_EMAIL = os.environ.get("BREVO_SENDER_EMAIL", "")
BREVO_SENDER_NAME = os.environ.get("BREVO_SENDER_NAME", "Quran Moallim")
BREVO_API_URL = os.environ.get("BREVO_API_URL", "https://api.brevo.com/v3/smtp/email")
try:
    RESET_CODE_MINUTES = max(5, int(os.environ.get("RESET_CODE_MINUTES", "15")))
except ValueError:
    RESET_CODE_MINUTES = 15

# --- Browser access -------------------------------------------------------
# The deployed Cloudflare frontend. Stored without a trailing slash because
# CORS/CSRF origins must be scheme://host (optionally :port). Override with
# FRONTEND_ORIGIN when the Worker gets a custom domain.
FRONTEND_ORIGIN = os.environ.get(
    "FRONTEND_ORIGIN", "https://quranmoallim-frontend.quranmoallim1.workers.dev"
).strip().rstrip("/")

# --- Cloudinary -------------------------------------------------------
# Cloudinary image upload configuration for landing page featured images.
# Set these environment variables (never commit API secrets):
#   CLOUDINARY_CLOUD_NAME
#   CLOUDINARY_API_KEY
#   CLOUDINARY_API_SECRET
CLOUDINARY_CLOUD_NAME = os.environ.get("CLOUDINARY_CLOUD_NAME", "")
CLOUDINARY_API_KEY = os.environ.get("CLOUDINARY_API_KEY", "")
CLOUDINARY_API_SECRET = os.environ.get("CLOUDINARY_API_SECRET", "").strip()

_cors = [o.strip().rstrip("/") for o in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()]
if FRONTEND_ORIGIN not in _cors:
    _cors.append(FRONTEND_ORIGIN)
CORS_ALLOWED_ORIGINS = _cors

# django-cors-headers does not support wildcards in CORS_ALLOWED_ORIGINS.
# Use regexes for dynamic Cloudflare deployment hostnames.
_regexes = [r.strip() for r in os.environ.get("CORS_ALLOWED_ORIGIN_REGEXES", "").split(",") if r.strip()]
if ON_VERCEL:
    for _regex in (
        r"^https://([a-z0-9-]+\.)+pages\.dev$",
        r"^https://([a-z0-9-]+\.)+workers\.dev$",
    ):
        if _regex not in _regexes:
            _regexes.append(_regex)
CORS_ALLOWED_ORIGIN_REGEXES = _regexes

CORS_ALLOW_ALL_ORIGINS = False

# CSRF only applies to cookie/session auth (the Django admin). Token-authenticated
# API calls do not need it, so wildcards are deliberately NOT used here: any
# other Vercel/Cloudflare app must not be able to submit an admin form.
# Extra exact origins can be added with CSRF_TRUSTED_ORIGINS in the environment.
_csrf_extra = [o.strip().rstrip("/") for o in
               os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
CSRF_TRUSTED_ORIGINS = []
for _origin in (FRONTEND_ORIGIN, BACKEND_ORIGIN, PREVIEW_ORIGIN) + tuple(_cors) + tuple(_csrf_extra):
    if _origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_origin)

# HTTPS is terminated by Vercel. Trust its forwarded protocol header so
# Django does not redirect HTTPS requests back to HTTP.
if ON_VERCEL:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

LANGUAGE_CODE = "en-us"
# Academy operates in Pakistan; admin and server-side formatting use this zone.
# Stored datetimes remain UTC (USE_TZ=True). Frontend displays in each viewer's
# own browser timezone from epoch timestamps.
TIME_ZONE = os.environ.get("TIME_ZONE", "Asia/Karachi")
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
