"""
Configurações do IgrejaHub Backend (Django).

Reconstrução completa do backend anterior (Java/Spring Boot), mantendo o
mesmo contrato de API consumido pelo frontend (igreja-front): mesmos paths,
mesmo envelope de resposta (ApiResponse/PaginatedResponse/ErrorResponse) e
mesma lógica de multi-tenant/permissões.
"""

import os
from datetime import timedelta
from pathlib import Path
from urllib.parse import quote as url_quote

from corsheaders.defaults import default_headers
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def env(key, default=None):
    return os.environ.get(key, default)


def env_required(key, message):
    value = os.environ.get(key)
    if not value:
        raise RuntimeError(f"Variável de ambiente obrigatória ausente: {key} — {message}")
    return value


DEBUG = env("DEBUG", "false").lower() == "true"

# SECURITY WARNING: igual ao backend anterior, sem fallback inseguro — o
# processo deve falhar ao subir se o segredo não estiver configurado.
if DEBUG:
    SECRET_KEY = env("JWT_SECRET", "django-insecure-dev-only-change-me")
else:
    SECRET_KEY = env_required(
        "JWT_SECRET", "gere com: openssl rand -base64 64"
    )

ALLOWED_HOSTS = env("ALLOWED_HOSTS", "*").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "django_filters",
    "apps.common",
    "apps.organizations",
    "apps.permissions",
    "apps.roles",
    "apps.users",
    "apps.authentication",
    "apps.churches",
    "apps.congregations",
    "apps.members",
    "apps.finance",
    "apps.accounting",
    "apps.assets",
    "apps.documents",
    "apps.support",
    "apps.reports",
    "apps.audit",
    "apps.modules",
    "apps.plans",
    "apps.notifications",
    "apps.dashboard",
    "apps.platform_admin",
    "apps.billing",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    # Sessions/auth/messages só existem pro /admin/ nativo do Django — a API
    # REST em si continua 100% stateless via JWT (BlacklistAwareJWTAuthentication).
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "apps.common.middleware.RequestLoggingMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": env("DB_HOST", "localhost"),
        "PORT": env("DB_PORT", "5432"),
        "NAME": env("DB_NAME", "igrejahub"),
        "USER": env("DB_USER", "igrejahub"),
        "PASSWORD": env("DB_PASSWORD", "igrejahub123"),
        "CONN_MAX_AGE": 60,
    }
}

AUTH_USER_MODEL = "users.User"

# BCryptSHA256 mantido como hasher secundário só para compatibilidade, caso
# hashes do backend anterior (Java, BCryptPasswordEncoder) sejam importados
# depois — todo hash novo gerado por este backend usa o primeiro da lista
# (PBKDF2, padrão do Django).
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 6}},
]

_redis_password = env("REDIS_PASSWORD", "")
# A senha (gerada via `openssl rand -base64 32`) pode conter "/", "+" etc,
# que quebram o parsing da URL se não forem escapados — foi exatamente
# isso que corrompeu a conexão em produção (ValueError: Port could not be
# cast to integer value as '<pedaço da senha>').
_redis_auth = f":{url_quote(_redis_password, safe='')}@" if _redis_password else ""
REDIS_URL = f"redis://{_redis_auth}{env('REDIS_HOST', 'localhost')}:{env('REDIS_PORT', '6379')}/0"

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
    }
}

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# Uploads — equivalente ao `file:/app/uploads/` servido em `/uploads/**`
# pelo backend Java (application.yml `web.resources.static-locations`).
MEDIA_URL = "/uploads/"
MEDIA_ROOT = BASE_DIR / "uploads"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "apps.authentication.authentication.BlacklistAwareJWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
    ),
    "EXCEPTION_HANDLER": "apps.common.exceptions.api_exception_handler",
    "DATETIME_FORMAT": "%Y-%m-%dT%H:%M:%S.%f",
    "DATE_FORMAT": "%Y-%m-%d",
    # Sem isso, todo DecimalField (price, latitude/longitude, amount,
    # depreciationRate etc.) sai como string no JSON ("49.90" em vez de
    # 49.90) — o frontend trata esses campos como number (ex.: p.price
    # .toFixed(2) em Igrejas.tsx), e string não tem .toFixed().
    "COERCE_DECIMAL_TO_STRING": False,
}

# JWT — mesmas durações do backend anterior (JWT_ACCESS_EXPIRATION em
# segundos, padrão 900 = 15min; JWT_REFRESH_EXPIRATION padrão 604800 = 7 dias).
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(seconds=int(env("JWT_ACCESS_EXPIRATION", "900"))),
    "REFRESH_TOKEN_LIFETIME": timedelta(seconds=int(env("JWT_REFRESH_EXPIRATION", "604800"))),
    "ROTATE_REFRESH_TOKENS": False,
    "ALGORITHM": "HS512",
    "SIGNING_KEY": SECRET_KEY,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "userId",
    "TOKEN_TYPE_CLAIM": "type",
    "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
}

CORS_ALLOWED_ORIGINS = [
    o.strip() for o in env(
        "CORS_ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5000"
    ).split(",") if o.strip()
]
CORS_ALLOW_CREDENTIALS = True

# Headers customizados que o http.ts do frontend manda em toda requisição
# para resolver o contexto de tenant (ROOT global/filtrado, Igreja,
# Congregação) — sem isso o preflight OPTIONS falha no navegador (curl
# nunca passa por preflight, por isso isso nunca apareceu nos testes via
# curl feitos até agora) e TODA requisição autenticada é bloqueada pelo
# próprio navegador antes de sequer sair para o servidor.
CORS_ALLOW_HEADERS = list(default_headers) + [
    "x-root-mode",
    "x-church-id",
    "x-congregation-id",
]

# O /admin/ nativo do Django usa sessão/cookie (não JWT), então precisa do
# CSRF_TRUSTED_ORIGINS — reaproveita as mesmas origens do CORS. Necessário
# porque o Django 4+ valida o header Origin/Referer do POST contra essa
# lista quando o site roda atrás de um proxy reverso (Nginx) em HTTPS.
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS

# O Nginx já manda X-Forwarded-Proto: https (ver location /admin/ e /
# do site) — sem isso o Django acha que a requisição chegou em HTTP puro
# (o gunicorn interno não fala TLS) e a validação de HTTPS do CSRF falha.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

FRONTEND_URL = env("FRONTEND_URL", "http://localhost:5000")
ROOT_EMAIL = env("ROOT_EMAIL", "admin@igrejahub.com")
ROOT_PASSWORD = env("ROOT_PASSWORD", "Root@2024#Secure")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {"format": "%(asctime)s [%(levelname)s] %(name)s - %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "default"},
    },
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
}
