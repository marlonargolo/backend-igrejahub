"""
Geração de tokens equivalente ao JwtService do backend anterior: mesmas
claims (sub, organizationId, churchId, congregationId, userId, email) e
blacklist de refresh token no Redis (mesmo mecanismo do TokenBlacklistService
— chave por jti, TTL = validade restante do token).
"""

from django_redis import get_redis_connection
from rest_framework_simplejwt.tokens import RefreshToken

BLACKLIST_PREFIX = "token_blacklist:"


def generate_tokens(user):
    refresh = RefreshToken.for_user(user)
    _set_common_claims(refresh, user)
    refresh["type"] = "refresh"

    access = refresh.access_token
    _set_common_claims(access, user)

    return str(access), str(refresh)


def _set_common_claims(token, user):
    token["sub"] = user.email
    token["organizationId"] = user.organization_id
    token["churchId"] = user.church_id
    token["congregationId"] = user.congregation_id
    token["email"] = user.email


def is_blacklisted(jti):
    conn = get_redis_connection("default")
    return conn.exists(f"{BLACKLIST_PREFIX}{jti}") == 1


def blacklist_token(jti, remaining_seconds):
    if remaining_seconds <= 0:
        return
    conn = get_redis_connection("default")
    conn.setex(f"{BLACKLIST_PREFIX}{jti}", int(remaining_seconds), "1")
