from apps.audit.services import log_action
from apps.common.exceptions import BusinessException, ResourceNotFoundException
from apps.common.pagination import paginate
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from .models import Congregation, CongregationLeader, ServiceSchedule
from .serializers import (
    AddLeaderSerializer,
    AddServiceScheduleSerializer,
    CongregationDto,
    CongregationLeaderDto,
    CreateCongregationSerializer,
    ServiceScheduleDto,
    UpdateCongregationSerializer,
)
from .services import get_congregations_queryset


class CongregationListView(BaseAPIView):
    permission_classes = [HasPermission("SETTINGS_VIEW")]

    def get(self, request):
        qs = get_congregations_queryset(TenantContext.get_current_tenant())
        church_id = request.query_params.get("churchId")
        if church_id:
            qs = qs.filter(church_id=church_id)
        search = request.query_params.get("search")
        if search:
            qs = qs.filter(name__icontains=search)
        qs = qs.order_by("name")
        return api_success(paginate(request, qs, CongregationDto))

    def post(self, request):
        if not request.user.has_permission("SETTINGS_UPDATE"):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)
        serializer = CreateCongregationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if SecurityUtils.can_view_all():
            church_id = data.get("churchId")
            if not church_id:
                raise BusinessException("Selecione a Igreja para a congregação.")
        else:
            church_id = SecurityUtils.get_effective_church_id()
            if not church_id:
                raise BusinessException("Selecione a Igreja para a congregação.")

        congregation = Congregation.objects.create(
            organization_id=TenantContext.get_current_tenant(),
            church_id=church_id,
            name=data["name"],
            city=data.get("city"),
            state=data.get("state"),
            address=data.get("address"),
            pastor_id=data.get("pastorId"),
            status=data.get("status", "ACTIVE"),
        )
        return api_success(CongregationDto(congregation).data)


class CongregationDetailView(BaseAPIView):
    permission_classes = [HasPermission("SETTINGS_VIEW")]

    def _get_object(self, pk):
        qs = get_congregations_queryset(TenantContext.get_current_tenant())
        try:
            return qs.get(id=pk)
        except Congregation.DoesNotExist:
            raise ResourceNotFoundException("Congregation", pk)

    def get(self, request, pk):
        congregation = self._get_object(pk)
        data = CongregationDto(congregation).data
        data["leaders"] = CongregationLeaderDto(
            CongregationLeader.objects.filter(congregation_id=pk), many=True
        ).data
        data["services"] = ServiceScheduleDto(
            ServiceSchedule.objects.filter(congregation_id=pk), many=True
        ).data
        return api_success(data)

    def put(self, request, pk):
        if not request.user.has_permission("SETTINGS_UPDATE"):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)
        congregation = self._get_object(pk)
        serializer = UpdateCongregationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        for field, attr in [
            ("name", "name"), ("city", "city"), ("state", "state"), ("address", "address"),
            ("status", "status"), ("pastorId", "pastor_id"),
        ]:
            if field in serializer.validated_data:
                setattr(congregation, attr, serializer.validated_data[field])
        congregation.save()
        return api_success(CongregationDto(congregation).data)

    def delete(self, request, pk):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission("SETTINGS_UPDATE")):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)
        congregation = self._get_object(pk)
        congregation.status = "INACTIVE"
        congregation.save(update_fields=["status"])
        return api_success()


class CongregationLeadersView(BaseAPIView):
    permission_classes = [HasPermission("SETTINGS_UPDATE")]

    def post(self, request, pk):
        serializer = AddLeaderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        leader = CongregationLeader.objects.create(congregation_id=pk, **serializer.validated_data)
        log_action("ADD_CONGREGATION_LEADER", "CONGREGATION", pk, None, serializer.validated_data)
        return api_success(CongregationLeaderDto(leader).data)


class ServiceSchedulesView(BaseAPIView):
    permission_classes = [HasPermission("SETTINGS_UPDATE")]

    def post(self, request, pk):
        serializer = AddServiceScheduleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        schedule = ServiceSchedule.objects.create(congregation_id=pk, **serializer.validated_data)
        return api_success(ServiceScheduleDto(schedule).data)
