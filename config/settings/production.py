
from .base import *

# Production mode
DEBUG = False

# ALLOWED_HOSTS is inherited from base.py.
# Configure ALLOWED_HOSTS through environment variables.

# Security settings
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Enable HTTPS redirect in production.
SECURE_SSL_REDIRECT = True

# Render and other reverse proxies
SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)


from .base import *

# Production mode
DEBUG = False

# ALLOWED_HOSTS inherited from base.py

# Security settings
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# HTTPS
SECURE_SSL_REDIRECT = True

SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)

# WhiteNoise static files configuration

STORAGES = {
    "default": {
        "BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
