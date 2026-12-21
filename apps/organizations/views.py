from apps.common.exceptions import ResourceNotFoundException
from apps.common.pagination import paginate
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from .models import Organization
from .serializers import CreateOrganizationSerializer, OrganizationDto, UpdateOrganizationSerializer

_FIELD_MAP = {
    "name": "name", "legalName": "legal_name", "cnpj": "cnpj", "email": "email",
    "phone": "phone", "address": "address", "city": "city", "state": "state",
    "zipCode": "zip_code", "country": "country", "logoUrl": "logo_url",
    "plan": "plan", "active": "active",
}


class OrganizationListView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request):
        qs = Organization.objects.all().order_by("name")
        return api_success(paginate(request, qs, OrganizationDto))

    def post(self, request):
        serializer = CreateOrganizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        org = Organization(active=True)
        for field, attr in _FIELD_MAP.items():
            if field in serializer.validated_data:
                setattr(org, attr, serializer.validated_data[field])
        org.save()
        return api_success(OrganizationDto(org).data)


class OrganizationDetailView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def _get(self, pk):
        try:
            return Organization.objects.get(id=pk)
        except Organization.DoesNotExist:
            raise ResourceNotFoundException("Organization", pk)

    def get(self, request, pk):
        return api_success(OrganizationDto(self._get(pk)).data)

    def put(self, request, pk):
        org = self._get(pk)
        serializer = UpdateOrganizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        for field, attr in _FIELD_MAP.items():
            if field in serializer.validated_data:
                setattr(org, attr, serializer.validated_data[field])
        org.save()
        return api_success(OrganizationDto(org).data)

    def delete(self, request, pk):
        org = self._get(pk)
        org.active = False
        org.save(update_fields=["active"])
        return api_success()


class CurrentOrganizationView(BaseAPIView):
    def get(self, request):
        org_id = TenantContext.get_current_tenant()
        try:
            org = Organization.objects.get(id=org_id)
        except Organization.DoesNotExist:
            raise ResourceNotFoundException("Organization", org_id)
        return api_success(OrganizationDto(org).data)
