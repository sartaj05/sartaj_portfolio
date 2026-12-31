import os
from pathlib import Path
from decouple import config

# --------------------------------------------------
# Base Directory
# --------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent

# --------------------------------------------------
# Security
# --------------------------------------------------
INSECURE_DEFAULT_SECRET_KEY = "your-secret-key-here-change-in-production"
SECRET_KEY = config("DJANGO_SECRET_KEY", default=INSECURE_DEFAULT_SECRET_KEY)
DEBUG = config("DEBUG", default="True") == "True"

ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    "sartaj-portfolio-2hb2.onrender.com",
]
CUSTOM_DOMAIN = config("CUSTOM_DOMAIN", default="").strip().lower().strip("/")
if CUSTOM_DOMAIN and CUSTOM_DOMAIN not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(CUSTOM_DOMAIN)

# --------------------------------------------------
# Installed Apps
# --------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "portfolio",
]

# --------------------------------------------------
# Middleware
# --------------------------------------------------
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "portfolio.middleware.PortfolioSecurityHeadersMiddleware",
    "portfolio.middleware.PortfolioRequestContextMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "portfolio.middleware.PortfolioMetricsMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# --------------------------------------------------
# URLs / WSGI
# --------------------------------------------------
ROOT_URLCONF = "sartaj_portfolio.urls"
WSGI_APPLICATION = "sartaj_portfolio.wsgi.application"

# --------------------------------------------------
# Templates
# --------------------------------------------------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "portfolio.context_processors.site_metadata",
            ],
        },
    },
]

# --------------------------------------------------
# Content management uses SQLite by default. View loaders still fall back to
# code-backed content when the database is disabled, empty, or not migrated.
# --------------------------------------------------
CONTENT_DB_ENABLED = config("CONTENT_DB_ENABLED", cast=bool, default=True)
CONTENT_DB_PATH = config("CONTENT_DB_PATH", default=str(BASE_DIR / "db.sqlite3"))
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": CONTENT_DB_PATH,
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --------------------------------------------------
# Internationalization
# --------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# --------------------------------------------------
# Static Files
# --------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STATICFILES_DIRS = [BASE_DIR / "static"] if os.path.exists(BASE_DIR / "static") else []

STORAGES = {
    "staticfiles": {
        "BACKEND": (
            "whitenoise.storage.CompressedManifestStaticFilesStorage"
            if not DEBUG
            else "whitenoise.storage.CompressedStaticFilesStorage"
        ),
    },
}

# --------------------------------------------------
# Public site metadata and optional analytics
# --------------------------------------------------
SITE_URL = config("SITE_URL", default="https://sartaj-portfolio-2hb2.onrender.com").rstrip("/")
SITE_LASTMOD = config("SITE_LASTMOD", default="2026-12-17")
PLAUSIBLE_DOMAIN = config("PLAUSIBLE_DOMAIN", default="")

# --------------------------------------------------
# Email Configuration
# --------------------------------------------------
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = config("EMAIL_HOST", default="smtp.gmail.com")
EMAIL_PORT = config("EMAIL_PORT", cast=int, default=587)
EMAIL_USE_TLS = config("EMAIL_USE_TLS", cast=bool, default=True)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default=EMAIL_HOST_USER or "noreply@example.com")
CONTACT_RECIPIENT = config("CONTACT_RECIPIENT", default="sartaj.ahamad0502@gmail.com")
WEB3FORMS_ACCESS_KEY = config("WEB3FORMS_ACCESS_KEY", default="")
CONTACT_RATE_LIMIT_MAX = config("CONTACT_RATE_LIMIT_MAX", cast=int, default=5)
CONTACT_RATE_LIMIT_WINDOW = config("CONTACT_RATE_LIMIT_WINDOW", cast=int, default=900)
PORTFOLIO_EVENT_RETENTION_DAYS = config("PORTFOLIO_EVENT_RETENTION_DAYS", cast=int, default=90)
CONTACT_SUBMISSION_RETENTION_DAYS = config("CONTACT_SUBMISSION_RETENTION_DAYS", cast=int, default=365)

# For development/testing without email credentials
if not EMAIL_HOST_USER or not EMAIL_HOST_PASSWORD:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    print("WARNING: Email credentials not configured. Using console backend for development.")

# --------------------------------------------------
# Security Settings (Smart HTTPS Detection)
# --------------------------------------------------
# Check if running on production server (Render, Heroku, etc.)
IS_PRODUCTION = config("ENV", default="") == "production" or not DEBUG

# Get the protocol from environment or auto-detect
USE_HTTPS = config("USE_HTTPS", default="auto")

if USE_HTTPS == "auto":
    # Auto-detect: Use HTTPS only in production
    ENABLE_HTTPS = IS_PRODUCTION
else:
    # Manual override from environment variable
    ENABLE_HTTPS = USE_HTTPS.lower() in ["true", "1", "yes"]

if ENABLE_HTTPS:
    # Trust the HTTPS scheme reported by the Render load balancer.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # HTTPS enabled - Production security settings
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    print("HTTPS mode enabled - secure settings active")
else:
    # HTTP only - Development settings
    SECURE_SSL_REDIRECT = False
    SESSION_COOKIE_SECURE = False
    CSRF_COOKIE_SECURE = False
    SECURE_HSTS_SECONDS = 0
    SECURE_BROWSER_XSS_FILTER = True  # Keep this for security
    SECURE_CONTENT_TYPE_NOSNIFF = True  # Keep this for security
    X_FRAME_OPTIONS = "DENY"  # Keep this for security
    print("HTTP mode - running in development (HTTPS redirects disabled)")

# --------------------------------------------------
# Logging Configuration
# --------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
        "request_console": {
            "class": "logging.StreamHandler",
            "formatter": "request",
        },
    },
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {message}",
            "style": "{",
        },
        "request": {
            "format": "{message}",
            "style": "{",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "portfolio.request": {
            "handlers": ["request_console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

# --------------------------------------------------
# Create logs directory
# --------------------------------------------------
LOGS_DIR = BASE_DIR / "logs"
if not LOGS_DIR.exists():
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
