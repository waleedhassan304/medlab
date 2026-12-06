from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


class ExpiringTokenAuthentication(TokenAuthentication):
    """DRF token that stops working after AUTH_TOKEN_TTL_HOURS (default 12). Login issues a fresh token."""

    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        ttl = timedelta(hours=getattr(settings, 'AUTH_TOKEN_TTL_HOURS', 12))
        if timezone.now() - token.created > ttl:
            token.delete()
            raise AuthenticationFailed('Session expired. Please sign in again.')
        return user, token
