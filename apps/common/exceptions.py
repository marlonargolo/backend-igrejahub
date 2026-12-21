"""
Exceções de negócio e o exception handler global, equivalentes a
BusinessException/ResourceNotFoundException/GlobalExceptionHandler do
backend anterior — mesmo envelope de erro: {code, message, timestamp, details}.

Inclui os fixes já aplicados no backend anterior nesta mesma sessão: erro de
cliente (parâmetro ausente, corpo malformado, método/rota inexistente) devolve
400/404/405 em vez de mascarar como 500 "erro interno do servidor".
"""

import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.http import Http404
from django.utils import timezone
from rest_framework import exceptions as drf_exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_default_handler

logger = logging.getLogger(__name__)


class BusinessException(Exception):
    """Erro de regra de negócio — equivalente a BusinessException."""

    def __init__(self, message, code="BUSINESS_ERROR", status=400, details=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status = status
        self.details = details


class ResourceNotFoundException(BusinessException):
    def __init__(self, entity, identifier):
        super().__init__(
            f"{entity} não encontrado: {identifier}",
            code="NOT_FOUND",
            status=404,
        )


class TenantAccessDeniedException(BusinessException):
    def __init__(self, message="Acesso não autorizado a este recurso"):
        super().__init__(message, code="TENANT_ACCESS_DENIED", status=403)


class AccountingAccessDeniedException(BusinessException):
    def __init__(self, message="Acesso não autorizado à contabilidade desta Igreja"):
        super().__init__(message, code="ACCOUNTING_ACCESS_DENIED", status=403)


class MissingParameterError(BusinessException):
    def __init__(self, param_name):
        super().__init__(
            f"Parâmetro obrigatório ausente: '{param_name}'",
            code="MISSING_PARAMETER",
            status=400,
        )


def _error_body(code, message, details=None):
    return {
        "code": code,
        "message": message,
        "timestamp": timezone.now().isoformat(),
        "details": details,
    }


def _first_message(value):
    if isinstance(value, (list, tuple)) and value:
        return str(value[0])
    if isinstance(value, dict) and value:
        return _first_message(next(iter(value.values())))
    return str(value)


def api_exception_handler(exc, context):
    if isinstance(exc, BusinessException):
        return Response(
            _error_body(exc.code, exc.message, exc.details), status=exc.status
        )

    if isinstance(exc, drf_exceptions.ValidationError):
        detail = exc.detail
        details = None
        if isinstance(detail, dict):
            details = {field: _first_message(msgs) for field, msgs in detail.items()}
        return Response(
            _error_body("VALIDATION_ERROR", "Dados inválidos", details), status=422
        )

    if isinstance(exc, DjangoValidationError):
        return Response(
            _error_body("VALIDATION_ERROR", "Dados inválidos", exc.message_dict
                         if hasattr(exc, "message_dict") else None),
            status=422,
        )

    if isinstance(exc, (drf_exceptions.AuthenticationFailed, drf_exceptions.NotAuthenticated)):
        return Response(
            _error_body("INVALID_CREDENTIALS", "Credenciais inválidas"), status=401
        )

    if isinstance(exc, drf_exceptions.PermissionDenied):
        return Response(_error_body("ACCESS_DENIED", "Acesso negado"), status=403)

    if isinstance(exc, (drf_exceptions.NotFound, Http404)):
        return Response(
            _error_body("NOT_FOUND", "Endpoint não encontrado"), status=404
        )

    if isinstance(exc, drf_exceptions.MethodNotAllowed):
        return Response(
            _error_body(
                "METHOD_NOT_ALLOWED",
                f"Método '{context['request'].method}' não suportado para este endpoint",
            ),
            status=405,
        )

    if isinstance(exc, drf_exceptions.ParseError):
        return Response(
            _error_body("MALFORMED_REQUEST_BODY", "Corpo da requisição ausente ou mal formado"),
            status=400,
        )

    if isinstance(exc, IntegrityError):
        logger.warning("Data integrity violation: %s", exc)
        return Response(
            _error_body(
                "DATA_INTEGRITY_VIOLATION",
                "Operação viola restrições de integridade dos dados",
            ),
            status=409,
        )

    # Deixa o DRF tratar o que ele já souber (ex.: Throttled) antes do catch-all.
    response = drf_default_handler(exc, context)
    if response is not None:
        return response

    logger.exception("Unexpected error")
    return Response(_error_body("INTERNAL_ERROR", "Erro interno do servidor"), status=500)


def django_404_handler(request, exception=None):
    """Para rotas que nem chegam a bater num ViewSet do DRF (equivalente ao
    NoResourceFoundException do backend anterior)."""
    from django.http import JsonResponse

    return JsonResponse(_error_body("NOT_FOUND", "Endpoint não encontrado"), status=404)


def django_500_handler(request):
    from django.http import JsonResponse

    logger.exception("Unexpected error (fora do DRF)")
    return JsonResponse(_error_body("INTERNAL_ERROR", "Erro interno do servidor"), status=500)
