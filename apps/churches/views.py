from apps.audit.services import log_action
from apps.common.exceptions import BusinessException, ResourceNotFoundException
from apps.common.pagination import paginate
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView
from apps.congregations.models import Congregation
from apps.congregations.serializers import CongregationDto
from apps.plans.models import Plan

from .models import Church
from .serializers import ChurchDto, CreateChurchSerializer, UpdateChurchSerializer
from .services import create_church, get_churches_queryset


class ChurchListView(BaseAPIView):
    permission_classes = [HasPermission("SETTINGS_VIEW")]

    def get(self, request):
        qs = get_churches_queryset(request.user, TenantContext.get_current_tenant()).order_by("name")
        return api_success(paginate(request, qs, ChurchDto))

    def post(self, request):
        self._require_root(request)
        serializer = CreateChurchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        church, admin_name, admin_email, raw_password = create_church(
            TenantContext.get_current_tenant(), serializer.validated_data
        )
        return api_success(
            {
                "church": ChurchDto(church).data,
                "admin": {"name": admin_name, "email": admin_email, "password": raw_password},
                "message": "Igreja criada com sucesso. Guarde estas credenciais — a senha não será exibida novamente.",
            }
        )

    @staticmethod
    def _require_root(request):
        if not request.user.has_permission("ROOT_ACCESS"):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


class ChurchDetailView(BaseAPIView):
    permission_classes = [HasPermission("SETTINGS_VIEW")]

    def _get_object(self, request, pk):
        qs = get_churches_queryset(request.user, TenantContext.get_current_tenant())
        try:
            return qs.get(id=pk)
        except Church.DoesNotExist:
            raise ResourceNotFoundException("Church", pk)

    def get(self, request, pk):
        return api_success(ChurchDto(self._get_object(request, pk)).data)

    def put(self, request, pk):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission("SETTINGS_UPDATE")):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)
        church = self._get_object(request, pk)
        serializer = UpdateChurchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        for field, attr in [
            ("name", "name"), ("city", "city"), ("state", "state"), ("address", "address"),
            ("zipCode", "zip_code"), ("phone", "phone"), ("email", "email"), ("cnpj", "cnpj"),
            ("logoUrl", "logo_url"),
        ]:
            if field in serializer.validated_data:
                setattr(church, attr, serializer.validated_data[field])
        church.save()
        return api_success(ChurchDto(church).data)


class MyChurchView(BaseAPIView):
    def get(self, request):
        church_id = SecurityUtils.get_effective_church_id() or request.user.church_id
        if church_id is None:
            raise BusinessException("Seu usuário não está vinculado a nenhuma Igreja.")
        try:
            church = Church.objects.get(id=church_id, organization_id=TenantContext.get_current_tenant())
        except Church.DoesNotExist:
            raise ResourceNotFoundException("Church", church_id)
        return api_success(ChurchDto(church).data)


class ChurchCongregationsView(BaseAPIView):
    permission_classes = [HasPermission("SETTINGS_VIEW")]

    def get(self, request, pk):
        qs = Congregation.objects.filter(
            organization_id=TenantContext.get_current_tenant(), church_id=pk
        ).order_by("name")
        return api_success(CongregationDto(qs, many=True).data)


class ChurchPlanView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def put(self, request, pk):
        try:
            church = Church.objects.get(id=pk, organization_id=TenantContext.get_current_tenant())
        except Church.DoesNotExist:
            raise ResourceNotFoundException("Church", pk)
        plan_id = request.data.get("planId")
        if plan_id is None:
            church.plan = None
        else:
            try:
                church.plan = Plan.objects.get(id=plan_id)
            except Plan.DoesNotExist:
                raise ResourceNotFoundException("Plan", plan_id)
        church.save(update_fields=["plan"])
        log_action("SET_CHURCH_PLAN", "CHURCH", church.id, None, {"planId": plan_id})
        return api_success(ChurchDto(church).data)


class ChurchStatusView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def put(self, request, pk):
        try:
            church = Church.objects.get(id=pk, organization_id=TenantContext.get_current_tenant())
        except Church.DoesNotExist:
            raise ResourceNotFoundException("Church", pk)
        status = request.data.get("status")
        if status not in ("ACTIVE", "INACTIVE"):
            raise BusinessException("Status inválido")
        church.status = status
        church.save(update_fields=["status"])
        log_action("SET_CHURCH_STATUS", "CHURCH", church.id, None, {"status": status})
        return api_success(ChurchDto(church).data)
