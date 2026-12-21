import logging
import time

logger = logging.getLogger("apps.request")


class RequestLoggingMiddleware:
    """Equivalente ao RequestLoggingFilter do backend anterior."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.monotonic()
        response = self.get_response(request)
        duration_ms = int((time.monotonic() - start) * 1000)
        logger.info("%s %s -> %s (%d ms)", request.method, request.path, response.status_code, duration_ms)
        return response
