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

from django.db.models import Q

from .models import Church
from .serializers import ChurchDto, CreateChurchSerializer, UpdateChurchSerializer
from .services import create_church, deactivate_church, get_churches_queryset


class ChurchListView(BaseAPIView):
    permission_classes = [HasPermission("SETTINGS_VIEW")]

    def get(self, request):
        qs = get_churches_queryset(request.user, TenantContext.get_current_tenant()).order_by("name")
        params = request.query_params
        search = params.get("search")
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(city__icontains=search))
        if params.get("city"):
            qs = qs.filter(city__icontains=params["city"])
        if params.get("state"):
            qs = qs.filter(state__iexact=params["state"])
        if params.get("status"):
            qs = qs.filter(status__iexact=params["status"])
        if params.get("planId"):
            qs = qs.filter(plan_id=params["planId"])
        if params.get("dateFrom"):
            qs = qs.filter(created_at__gte=params["dateFrom"])
        if params.get("dateTo"):
            qs = qs.filter(created_at__lte=params["dateTo"])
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
        data = serializer.validated_data
        for field, attr in [
            ("name", "name"), ("city", "city"), ("state", "state"), ("address", "address"),
            ("zipCode", "zip_code"), ("phone", "phone"), ("email", "email"), ("cnpj", "cnpj"),
            ("logoUrl", "logo_url"), ("status", "status"),
        ]:
            if field in data:
                setattr(church, attr, data[field])
        if "planId" in data:
            # Contrato real do frontend: churchesService.update() já manda
            # planId no mesmo PUT (o endpoint dedicado /plan nunca é chamado).
            if data["planId"] is None:
                church.plan = None
            else:
                from apps.plans.models import Plan

                try:
                    church.plan = Plan.objects.get(id=data["planId"])
                except Plan.DoesNotExist:
                    raise ResourceNotFoundException("Plan", data["planId"])
        church.save()
        return api_success(ChurchDto(church).data)

    def delete(self, request, pk):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission("SETTINGS_UPDATE")):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)
        church = self._get_object(request, pk)
        deactivate_church(church)
        return api_success()


class ChurchLogoView(BaseAPIView):
    """Contrato real do frontend (churches.service.ts::uploadLogo): POST
    multipart `file`."""

    permission_classes = [HasPermission("SETTINGS_UPDATE")]

    def post(self, request, pk):
        qs = get_churches_queryset(request.user, TenantContext.get_current_tenant())
        try:
            church = qs.get(id=pk)
        except Church.DoesNotExist:
            raise ResourceNotFoundException("Church", pk)
        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            raise BusinessException("Parâmetro obrigatório ausente: 'file'")

        import os
        import uuid

        from django.conf import settings
        from django.core.files.storage import default_storage

        ext = os.path.splitext(uploaded_file.name)[1]
        saved_path = default_storage.save(f"church_logos/{uuid.uuid4()}{ext}", uploaded_file)
        church.logo_url = settings.MEDIA_URL + saved_path
        church.save(update_fields=["logo_url"])
        return api_success({"logoUrl": church.logo_url})


class MyChurchView(BaseAPIView):
    """Contrato real do frontend (AppContext.tsx/ChurchSelection.tsx): esse
    endpoint sempre devolve uma LISTA de Igrejas (não uma única) — é a tela
    pós-login de "escolha sua Igreja". ROOT vê todas as Igrejas da
    organização; os demais veem a própria Igreja, mais quaisquer outras
    com acesso explícito via UserChurchAccess (admin multi-Igreja)."""

    def get(self, request):
        organization_id = TenantContext.get_current_tenant()
        if SecurityUtils.can_view_all():
            qs = Church.objects.filter(organization_id=organization_id).order_by("name")
        else:
            from apps.users.models import UserChurchAccess

            church_ids = set(
                UserChurchAccess.objects.filter(user_id=request.user.id).values_list("church_id", flat=True)
            )
            if request.user.church_id:
                church_ids.add(request.user.church_id)
            qs = Church.objects.filter(id__in=church_ids, organization_id=organization_id).order_by("name")
        return api_success(ChurchDto(qs, many=True).data)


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
