"""Envelope de resposta igual ao backend anterior: ApiResponse<T>."""

from rest_framework.response import Response


def api_success(data=None, message=None, meta=None, status=200):
    return Response(
        {"success": True, "data": data, "message": message, "meta": meta},
        status=status,
    )
