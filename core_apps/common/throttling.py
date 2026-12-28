from rest_framework.permissions import SAFE_METHODS
from rest_framework.throttling import ScopedRateThrottle, SimpleRateThrottle


class WriteScopedThrottle(ScopedRateThrottle):
    """Limits a view's `throttle_scope`, but never limits reading."""

    def allow_request(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return super().allow_request(request, view)


class EmailAddressThrottle(SimpleRateThrottle):
    """Limits the emails one address can be sent, whoever asks for them."""

    scope = "email_address"

    def get_cache_key(self, request, view):
        data = request.data
        email = data.get("email") if hasattr(data, "get") else None
        if not email:
            return None
        return self.cache_format % {
            "scope": self.scope,
            "ident": str(email).strip().lower(),
        }
