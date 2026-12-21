from apps.audit.services import log_action
from apps.common.exceptions import BusinessException, ResourceNotFoundException
from apps.common.pagination import paginate
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from .models import Asset, AssetCategory
from .serializers import (
    AssetCategoryDto,
    AssetDto,
    CreateAssetCategorySerializer,
    CreateAssetSerializer,
    UpdateAssetSerializer,
)
from .services import get_assets_queryset

ASSET_FIELD_MAP = {
    "code": "code", "description": "description", "location": "location",
    "notes": "notes", "serialNumber": "serial_number", "manufacturer": "manufacturer",
    "model": "model", "status": "status",
    "warrantyEndDate": "warranty_end_date", "acquisitionDate": "acquisition_date",
    "responsibleMemberId": "responsible_member_id", "responsibleUserId": "responsible_user_id",
}


def _resolve_category(category_id):
    try:
        return AssetCategory.objects.get(
            id=category_id, organization_id=TenantContext.get_current_tenant()
        )
    except AssetCategory.DoesNotExist:
        raise ResourceNotFoundException("AssetCategory", category_id)


def _resolve_church_congregation(data):
    """churchId/congregationId só são aceitos do corpo da requisição quando o
    ROOT está em modo global (sem Igreja filtrada); nesse caso churchId é
    obrigatório. Para todos os outros casos, Igreja vem do TenantContext, e a
    Congregação vem do contexto quando o usuário já está "entrado" numa, ou
    do corpo quando o usuário tem acesso à Igreja toda (mesma lógica usada
    em apps.documents para uploads)."""
    if SecurityUtils.can_view_all():
        church_id = data.get("churchId")
        if church_id is None:
            raise BusinessException("Selecione a Igreja para o patrimônio.")
        return church_id, data.get("congregationId")

    church_id = SecurityUtils.get_effective_church_id()
    congregation_id = TenantContext.get_current_congregation_id()
    if congregation_id is None:
        congregation_id = data.get("congregationId")
    return church_id, congregation_id


class AssetListView(BaseAPIView):
    permission_classes = [HasPermission("ASSET_VIEW")]

    def get(self, request):
        qs = get_assets_queryset(TenantContext.get_current_tenant())
        search = request.query_params.get("search")
        if search:
            qs = qs.filter(description__icontains=search)
        status = request.query_params.get("status")
        if status:
            qs = qs.filter(status__iexact=status)
        category_id = request.query_params.get("categoryId")
        if category_id:
            qs = qs.filter(category_id=category_id)
        qs = qs.order_by("-created_at")
        return api_success(paginate(request, qs, AssetDto))

    def post(self, request):
        self._check(request, "ASSET_CREATE")
        serializer = CreateAssetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        church_id, congregation_id = _resolve_church_congregation(data)
        category = _resolve_category(data["categoryId"])
        original_value_cents = int(data["originalValue"] * 100)
        asset = Asset.objects.create(
            organization_id=TenantContext.get_current_tenant(),
            church_id=church_id,
            congregation_id=congregation_id,
            code=data.get("code"),
            description=data["description"],
            category=category,
            original_value_cents=original_value_cents,
            current_value_cents=original_value_cents,
            acquisition_date=data["acquisitionDate"],
            location=data.get("location"),
            responsible_member_id=data.get("responsibleMemberId"),
            responsible_user_id=data.get("responsibleUserId"),
            status=data.get("status") or "ACTIVE",
            notes=data.get("notes"),
            serial_number=data.get("serialNumber"),
            manufacturer=data.get("manufacturer"),
            model=data.get("model"),
            warranty_end_date=data.get("warrantyEndDate"),
        )
        log_action("CREATE_ASSET", "ASSET", asset.id, None, AssetDto(asset).data)
        return api_success(AssetDto(asset).data)

    @staticmethod
    def _check(request, perm):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission(perm)):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


class AssetDetailView(BaseAPIView):
    permission_classes = [HasPermission("ASSET_VIEW")]

    def _get(self, pk):
        try:
            return get_assets_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except Asset.DoesNotExist:
            raise ResourceNotFoundException("Asset", pk)

    def get(self, request, pk):
        return api_success(AssetDto(self._get(pk)).data)

    def put(self, request, pk):
        self._check(request, "ASSET_UPDATE")
        asset = self._get(pk)
        serializer = UpdateAssetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        old_values = AssetDto(asset).data

        if "categoryId" in data:
            asset.category = _resolve_category(data["categoryId"])
        if "congregationId" in data:
            asset.congregation_id = data["congregationId"]
        if "originalValue" in data:
            asset.original_value_cents = int(data["originalValue"] * 100)
        if "currentValue" in data and data["currentValue"] is not None:
            asset.current_value_cents = int(data["currentValue"] * 100)
        for field, attr in ASSET_FIELD_MAP.items():
            if field in data:
                setattr(asset, attr, data[field])
        asset.save()
        log_action("UPDATE_ASSET", "ASSET", asset.id, old_values, AssetDto(asset).data)
        return api_success(AssetDto(asset).data)

    def delete(self, request, pk):
        self._check(request, "ASSET_DELETE")
        asset = self._get(pk)
        asset.delete()
        log_action("DELETE_ASSET", "ASSET", pk)
        return api_success()

    @staticmethod
    def _check(request, perm):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission(perm)):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


class AssetWriteOffView(BaseAPIView):
    """Contrato real do frontend (assets.service.ts::writeOff): POST com
    `reason` no corpo (não PATCH com query param)."""

    permission_classes = [HasPermission("ASSET_DELETE")]

    def post(self, request, pk):
        reason = request.data.get("reason")
        if not reason:
            raise BusinessException("Parâmetro obrigatório ausente: 'reason'")
        try:
            asset = get_assets_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except Asset.DoesNotExist:
            raise ResourceNotFoundException("Asset", pk)
        old_status = asset.status
        asset.status = "WRITTEN_OFF"
        asset.save(update_fields=["status"])
        log_action(
            "WRITE_OFF_ASSET", "ASSET", asset.id, {"status": old_status}, {"status": "WRITTEN_OFF", "reason": reason}
        )
        return api_success(AssetDto(asset).data)


class AssetCategoryListView(BaseAPIView):
    permission_classes = [HasPermission("ASSET_VIEW")]

    def get(self, request):
        qs = AssetCategory.objects.filter(
            organization_id=TenantContext.get_current_tenant()
        ).order_by("name")
        return api_success(AssetCategoryDto(qs, many=True).data)

    def post(self, request):
        self._check(request, "ASSET_CREATE")
        serializer = CreateAssetCategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        parent = None
        if data.get("parentId") is not None:
            try:
                parent = AssetCategory.objects.get(
                    id=data["parentId"], organization_id=TenantContext.get_current_tenant()
                )
            except AssetCategory.DoesNotExist:
                raise ResourceNotFoundException("AssetCategory", data["parentId"])
        category = AssetCategory.objects.create(
            organization_id=TenantContext.get_current_tenant(),
            name=data["name"],
            description=data.get("description"),
            parent=parent,
            depreciation_rate=data.get("depreciationRate"),
            useful_life_years=data.get("usefulLifeYears"),
            active=data.get("active", True),
        )
        log_action("CREATE_ASSET_CATEGORY", "ASSET_CATEGORY", category.id, None, AssetCategoryDto(category).data)
        return api_success(AssetCategoryDto(category).data)

    @staticmethod
    def _check(request, perm):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission(perm)):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


class AssetCategoryDetailView(BaseAPIView):
    permission_classes = [HasPermission("ASSET_VIEW")]

    def get(self, request, pk):
        try:
            category = AssetCategory.objects.get(
                id=pk, organization_id=TenantContext.get_current_tenant()
            )
        except AssetCategory.DoesNotExist:
            raise ResourceNotFoundException("AssetCategory", pk)
        return api_success(AssetCategoryDto(category).data)
