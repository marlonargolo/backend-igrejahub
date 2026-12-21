from apps.common.exceptions import ResourceNotFoundException, TenantAccessDeniedException
from apps.common.pagination import paginate
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from .models import ReportJob
from .serializers import CreateReportSerializer, ReportJobDto
from .services import create_report, get_reports_queryset


def _get_report_or_403(pk):
    """GET /reports/{id} não é escopado por user_id como a listagem — só
    checa se o relatório pertence à mesma organização do chamador."""
    try:
        report = ReportJob.objects.get(id=pk)
    except ReportJob.DoesNotExist:
        raise ResourceNotFoundException("ReportJob", pk)
    if report.organization_id != TenantContext.get_current_tenant():
        raise TenantAccessDeniedException()
    return report


class ReportListView(BaseAPIView):
    permission_classes = [HasPermission("REPORT_VIEW")]

    def get(self, request):
        qs = get_reports_queryset(
            TenantContext.get_current_tenant(), TenantContext.get_current_user_id()
        ).order_by("-created_at")
        return api_success(paginate(request, qs, ReportJobDto))

    def post(self, request):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission("REPORT_CREATE")):
            from apps.common.exceptions import BusinessException

            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)
        serializer = CreateReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        report = create_report(
            TenantContext.get_current_tenant(),
            TenantContext.get_current_user_id(),
            data["name"], data["type"], data["format"], data.get("filters"),
        )
        return api_success(ReportJobDto(report).data)


class ReportDetailView(BaseAPIView):
    permission_classes = [HasPermission("REPORT_VIEW")]

    def get(self, request, pk):
        return api_success(ReportJobDto(_get_report_or_403(pk)).data)


class ReportDownloadView(BaseAPIView):
    permission_classes = [HasPermission("REPORT_DOWNLOAD")]

    def get(self, request, pk):
        return api_success(ReportJobDto(_get_report_or_403(pk)).data)
