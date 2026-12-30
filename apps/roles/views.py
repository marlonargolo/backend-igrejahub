from apps.common.exceptions import ResourceNotFoundException
from apps.common.pagination import paginate
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.views import BaseAPIView
from apps.permissions.models import Permission

from .models import Role
from .serializers import CreateRoleSerializer, RoleAvailableDto, RoleDto, UpdateRoleSerializer


class RoleListView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request):
        qs = Role.objects.all().order_by("name")
        return api_success(paginate(request, qs, RoleDto))

    def post(self, request):
        serializer = CreateRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        role = Role.objects.create(name=data["name"], description=data.get("description"), active=True)
        if "permissionIds" in data:
            role.permissions.set(Permission.objects.filter(id__in=data["permissionIds"]))
        return api_success(RoleDto(role).data)


class RoleAvailableView(BaseAPIView):
    permission_classes = [HasPermission("USER_ROLE_MANAGE")]

    def get(self, request):
        qs = Role.objects.filter(active=True)
        if not request.user.has_permission("ROOT_ACCESS"):
            qs = qs.exclude(name="ROOT")
        return api_success(RoleAvailableDto(qs.order_by("name"), many=True).data)


class RoleDetailView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def _get(self, pk):
        try:
            return Role.objects.get(id=pk)
        except Role.DoesNotExist:
            raise ResourceNotFoundException("Role", pk)

    def get(self, request, pk):
        return api_success(RoleDto(self._get(pk)).data)

    def put(self, request, pk):
        role = self._get(pk)
        serializer = UpdateRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        for field in ["name", "description", "active"]:
            if field in data:
                setattr(role, field, data[field])
        role.save()
        if "permissionIds" in data:
            role.permissions.set(Permission.objects.filter(id__in=data["permissionIds"]))
        return api_success(RoleDto(role).data)
