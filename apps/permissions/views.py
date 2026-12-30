from apps.common.exceptions import ResourceNotFoundException
from apps.common.pagination import paginate
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.views import BaseAPIView

from .models import Permission
from .serializers import CreatePermissionSerializer, PermissionDto, UpdatePermissionSerializer


class PermissionListView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request):
        qs = Permission.objects.all().order_by("category", "name")
        return api_success(paginate(request, qs, PermissionDto))

    def post(self, request):
        serializer = CreatePermissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        permission = Permission.objects.create(active=True, **serializer.validated_data)
        return api_success(PermissionDto(permission).data)


class PermissionDetailView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def _get(self, pk):
        try:
            return Permission.objects.get(id=pk)
        except Permission.DoesNotExist:
            raise ResourceNotFoundException("Permission", pk)

    def get(self, request, pk):
        return api_success(PermissionDto(self._get(pk)).data)

    def put(self, request, pk):
        permission = self._get(pk)
        serializer = UpdatePermissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            setattr(permission, field, value)
        permission.save()
        return api_success(PermissionDto(permission).data)
