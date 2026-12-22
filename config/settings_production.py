import os

from django.core.exceptions import ImproperlyConfigured

from .settings import *


# ==========================================
# PRODUCTION SECURITY
# ==========================================

DEBUG = False

SECRET_KEY = os.environ.get("AGRISETU_SECRET_KEY", "")

if len(SECRET_KEY) < 50:

    raise ImproperlyConfigured(
        "A secure production SECRET_KEY is required."
    )


ALLOWED_HOSTS = [

    host.strip()

    for host in os.environ.get(
        "AGRISETU_ALLOWED_HOSTS", ""
    ).split(",")

    if host.strip()

]

if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:

    raise ImproperlyConfigured(
        "Configure the actual production hostname."
    )


CSRF_TRUSTED_ORIGINS = [

    origin.strip()

    for origin in os.environ.get(
        "AGRISETU_CSRF_TRUSTED_ORIGINS", ""
    ).split(",")

    if origin.strip()

]


# ==========================================
# HTTPS AND COOKIE SECURITY
# ==========================================

SECURE_SSL_REDIRECT = True

SESSION_COOKIE_SECURE = True

CSRF_COOKIE_SECURE = True

SESSION_COOKIE_HTTPONLY = True

SECURE_CONTENT_TYPE_NOSNIFF = True

SECURE_REFERRER_POLICY = "same-origin"

X_FRAME_OPTIONS = "DENY"


# Enable HSTS after confirming HTTPS works
# correctly on the production domain.

SECURE_HSTS_SECONDS = int(
    os.environ.get("AGRISETU_HSTS_SECONDS", "0")
)

SECURE_HSTS_INCLUDE_SUBDOMAINS = False

SECURE_HSTS_PRELOAD = False


ACCOUNT_RECOVERY_BASE_URL = os.environ.get(
    "ACCOUNT_RECOVERY_BASE_URL", ""
).rstrip("/")

if not ACCOUNT_RECOVERY_BASE_URL.startswith("https://"):

    raise ImproperlyConfigured(
        "Production account recovery requires an HTTPS URL."
    )