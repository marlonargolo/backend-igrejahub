"""Equivalente ao PasswordResetService do backend anterior."""

import logging
import uuid

from django.contrib.auth.hashers import make_password
from django_redis import get_redis_connection

from apps.common.exceptions import BusinessException
from apps.users.models import User

logger = logging.getLogger(__name__)

RESET_PREFIX = "password_reset:"
VERIFY_PREFIX = "email_verify:"
RESET_TTL_SECONDS = 3600
VERIFY_TTL_SECONDS = 86400


def send_reset_password_email(email):
    """Nunca revela se o email existe ou não (enumeração de usuários) —
    mesmo fix já aplicado no backend anterior nesta sessão: email
    desconhecido simplesmente não faz nada e retorna normalmente."""
    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        logger.info("Pedido de reset de senha para email não cadastrado: %s", email)
        return

    token = str(uuid.uuid4())
    conn = get_redis_connection("default")
    conn.setex(f"{RESET_PREFIX}{token}", RESET_TTL_SECONDS, user.email)

    logger.info("🔐 Token de reset para %s: %s", user.email, token)
    logger.info("📧 Link de reset: %s/reset-password?token=%s", "http://localhost:3000", token)


def reset_password(token, new_password):
    conn = get_redis_connection("default")
    key = f"{RESET_PREFIX}{token}"
    email = conn.get(key)
    if email is None:
        raise BusinessException("Token inválido ou expirado", code="BUSINESS_ERROR", status=400)
    email = email.decode() if isinstance(email, bytes) else email

    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        from apps.common.exceptions import ResourceNotFoundException

        raise ResourceNotFoundException("User", 0)

    user.password = make_password(new_password)
    user.save(update_fields=["password"])
    conn.delete(key)
    logger.info("✅ Senha resetada com sucesso para: %s", email)


def send_verification_email(user):
    token = str(uuid.uuid4())
    conn = get_redis_connection("default")
    conn.setex(f"{VERIFY_PREFIX}{token}", VERIFY_TTL_SECONDS, user.email)
    logger.info("📧 Token de verificação de email para %s: %s", user.email, token)


def verify_email(token):
    conn = get_redis_connection("default")
    key = f"{VERIFY_PREFIX}{token}"
    email = conn.get(key)
    if email is None:
        raise BusinessException("Token inválido ou expirado", code="BUSINESS_ERROR", status=400)
    email = email.decode() if isinstance(email, bytes) else email

    User.objects.filter(email=email).update(verified=True)
    conn.delete(key)
