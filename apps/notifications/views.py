from apps.common.responses import api_success
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from .models import Notification
from .serializers import NotificationDto


def _scoped_queryset(request):
    qs = Notification.objects.filter(
        organization_id=TenantContext.get_current_tenant(),
        user_id=TenantContext.get_current_user_id(),
    )
    church_id = request.query_params.get("churchId")
    if church_id:
        qs = qs.filter(church_id=church_id)
    return qs


class NotificationListView(BaseAPIView):
    def get(self, request):
        qs = _scoped_queryset(request).order_by("-created_at")
        return api_success(NotificationDto(qs, many=True).data)


class UnreadCountView(BaseAPIView):
    def get(self, request):
        count = _scoped_queryset(request).filter(read=False).count()
        return api_success({"unread": count})


class MarkAllReadView(BaseAPIView):
    def post(self, request):
        _scoped_queryset(request).filter(read=False).update(read=True)
        return api_success()
