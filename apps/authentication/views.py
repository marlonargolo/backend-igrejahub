from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.common.exceptions import BusinessException
from apps.common.responses import api_success
from apps.organizations.models import Organization
from apps.roles.models import Role
from apps.users.models import User

from . import password_reset
from .serializers import (
    ForgotPasswordSerializer,
    LoginSerializer,
    RefreshTokenSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
    VerifyEmailSerializer,
)
from .services import build_user_info
from .tokens import blacklist_token, generate_tokens


def _client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _login_response(user, access, refresh):
    from django.conf import settings

    return {
        "accessToken": access,
        "refreshToken": refresh,
        "tokenType": "Bearer",
        "expiresIn": int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()),
        "user": build_user_info(user),
    }


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise BusinessException("Credenciais inválidas", code="INVALID_CREDENTIALS", status=401)

        if user.is_locked():
            raise BusinessException("Conta bloqueada temporariamente", code="ACCOUNT_LOCKED", status=423)

        if not check_password(password, user.password):
            user.increment_failed_attempts()
            user.save(update_fields=["failed_attempts", "locked_until"])
            raise BusinessException("Credenciais inválidas", code="INVALID_CREDENTIALS", status=401)

        if not user.active:
            raise BusinessException("Usuário inativo", code="BUSINESS_ERROR", status=400)

        user.reset_failed_attempts()
        user.last_login_at = timezone.now()
        user.last_login_ip = _client_ip(request)
        user.save(update_fields=["failed_attempts", "locked_until", "last_login_at", "last_login_ip"])

        access, refresh = generate_tokens(user)
        return api_success(_login_response(user, access, refresh))


class MeView(APIView):
    def get(self, request):
        return api_success(build_user_info(request.user))


class RefreshView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        raw_token = serializer.validated_data["refreshToken"]

        try:
            token = RefreshToken(raw_token)
        except TokenError:
            raise BusinessException("Token inválido ou expirado", code="INVALID_TOKEN", status=401)

        if token.get("type") != "refresh":
            raise BusinessException("Token inválido", code="INVALID_TOKEN", status=401)

        from .tokens import is_blacklisted

        if is_blacklisted(token.get("jti")):
            raise BusinessException("Token inválido ou expirado", code="INVALID_TOKEN", status=401)

        try:
            user = User.objects.get(id=token["userId"])
        except User.DoesNotExist:
            raise BusinessException("Usuário não encontrado", code="BUSINESS_ERROR", status=400)

        access, new_refresh = generate_tokens(user)

        remaining = token.get("exp", 0) - int(timezone.now().timestamp())
        blacklist_token(token.get("jti"), remaining)

        from django.conf import settings

        return api_success(
            {
                "accessToken": access,
                "refreshToken": new_refresh,
                "tokenType": "Bearer",
                "expiresIn": int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()),
            }
        )


class LogoutView(APIView):
    def post(self, request):
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        if auth_header.startswith("Bearer "):
            raw_token = auth_header[7:]
            try:
                from rest_framework_simplejwt.tokens import AccessToken

                token = AccessToken(raw_token)
                remaining = token.get("exp", 0) - int(timezone.now().timestamp())
                blacklist_token(token.get("jti"), remaining)
            except TokenError:
                pass
        return api_success()


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if User.objects.filter(email=data["email"]).exists():
            raise BusinessException(
                f"Email já cadastrado: {data['email']}", code="EMAIL_ALREADY_EXISTS", status=400
            )

        with transaction.atomic():
            organization = Organization.objects.create(
                name=data["organizationName"],
                email=data["email"],
                cnpj=data.get("cnpj"),
                city=data.get("city"),
                state=data.get("state"),
                plan="FREE",
                active=True,
            )

            user = User(
                name=data["name"],
                email=data["email"],
                phone=data.get("phone"),
                organization_id=organization.id,
                active=True,
                verified=False,
                access_main_church=True,
                last_login_at=timezone.now(),
                last_login_ip=_client_ip(request),
            )
            user.password = make_password(data["password"])
            user.save()

            admin_role = Role.objects.filter(name="ADMIN").first()
            if admin_role:
                user.roles.add(admin_role)

        access, refresh = generate_tokens(user)
        return api_success(_login_response(user, access, refresh))


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        password_reset.send_reset_password_email(serializer.validated_data["email"])
        return api_success()


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        password_reset.reset_password(
            serializer.validated_data["token"], serializer.validated_data["newPassword"]
        )
        return api_success()


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        password_reset.verify_email(serializer.validated_data["token"])
        return api_success()
