from datetime import datetime

from apps.common.pagination import paginate
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from .models import AuditLog
from .serializers import AuditLogDto


def _parse_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_datetime(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


class AuditLogListView(BaseAPIView):
    permission_classes = [HasPermission("AUDIT_VIEW")]

    def get(self, request):
        qs = AuditLog.objects.filter(organization_id=TenantContext.get_current_tenant())

        church_id = _parse_int(request.query_params.get("churchId"))
        if church_id is not None:
            qs = qs.filter(church_id=church_id)

        user_id = _parse_int(request.query_params.get("userId"))
        if user_id is not None:
            qs = qs.filter(user_id=user_id)

        action = request.query_params.get("action")
        if action:
            qs = qs.filter(action=action)

        entity_type = request.query_params.get("entityType")
        if entity_type:
            qs = qs.filter(entity_type=entity_type)

        entity_id = _parse_int(request.query_params.get("entityId"))
        if entity_id is not None:
            qs = qs.filter(entity_id=entity_id)

        # Contrato real do frontend (admin.service.ts::auditLogs): dateFrom/dateTo.
        start_date = _parse_datetime(request.query_params.get("dateFrom"))
        if start_date is not None:
            qs = qs.filter(created_at__gte=start_date)

        end_date = _parse_datetime(request.query_params.get("dateTo"))
        if end_date is not None:
            qs = qs.filter(created_at__lte=end_date)

        return api_success(paginate(request, qs, AuditLogDto))
