from .base import *  # noqa
from .base import env

ADMINS = [("Edema Code", "edemacode@gmail.com")]

LOGGING["loggers"] = {  # type: ignore[name-defined]  # noqa: F821
    "django.security.DisallowedHost": {
        "handlers": [],
        "propagate": False,
    },
}

SECRET_KEY = env("DJANGO_SECRET_KEY")

DEBUG = False

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")

CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS")

# Railway terminates SSL at the proxy — required to avoid redirect loops
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# WhiteNoise — serve static files directly from gunicorn, no Nginx needed
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# Allow banner images up to 10MB (AI-generated images can be 4-8MB)
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024   # 10MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024   # 10MB

# Cloudinary — persistent media storage (Railway filesystem is ephemeral)
CLOUDINARY_STORAGE = {
    "CLOUD_NAME": env("CLOUDINARY_CLOUD_NAME"),
    "API_KEY": env("CLOUDINARY_API_KEY"),
    "API_SECRET": env("CLOUDINARY_API_SECRET"),
}
DEFAULT_FILE_STORAGE = "cloudinary_storage.storage.MediaCloudinaryStorage"
INSTALLED_APPS += ["cloudinary_storage", "cloudinary"]

# The Celery worker sends the email, so a request never waits for SMTP.
EMAIL_BACKEND = "djcelery_email.backends.CeleryEmailBackend"
EMAIL_HOST = env("EMAIL_HOST", default="smtp.gmail.com")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD")
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="edemacode@gmail.com")
DOMAIN = env("DOMAIN")
SITE_NAME = "Chapbook"

# Redis from Railway plugin (injected as REDIS_URL)
CELERY_BROKER_URL = env("REDIS_URL")
CELERY_RESULT_BACKEND = CELERY_BROKER_URL

# Shared by both gunicorn workers, so the request limits count every request.
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": CELERY_BROKER_URL,
        "KEY_PREFIX": "chapbook",
        # If Redis is down, the site keeps working without limits.
        "OPTIONS": {"IGNORE_EXCEPTIONS": True},
    }
}
DJANGO_REDIS_LOG_IGNORED_EXCEPTIONS = True

# CORS — add frontend origin when ready
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])

# JWT cookies — SameSite=None required for cross-origin cookie auth (frontend on different domain).
# Secure=True is required whenever SameSite=None is used (browser enforces this).
REST_AUTH = {
    **REST_AUTH,  # type: ignore[name-defined]  # noqa: F821
    "JWT_AUTH_SAMESITE": "None",
    "JWT_AUTH_SECURE": True,
}
