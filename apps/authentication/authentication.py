from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from .tokens import is_blacklisted


class BlacklistAwareJWTAuthentication(JWTAuthentication):
    """Mesmo mecanismo do TokenBlacklistService do backend anterior: um
    access token revogado no logout não pode mais ser usado, mesmo antes
    de expirar."""

    def get_validated_token(self, raw_token):
        validated_token = super().get_validated_token(raw_token)
        jti = validated_token.get("jti")
        if jti and is_blacklisted(jti):
            raise AuthenticationFailed("Token revogado", code="token_not_valid")
        return validated_token
