from django.contrib.auth.hashers import check_password, make_password
from django.db.models import Q

from apps.common.exceptions import BusinessException
from apps.common.pagination import paginate
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from . import services
from .serializers import (
    ChangePasswordSerializer,
    CreateUserSerializer,
    PermissionDto,
    SetAccessMainChurchSerializer,
    SetUserChurchSerializer,
    SetUserCongregationsSerializer,
    UpdateUserSerializer,
    UserDto,
)


class UserListView(BaseAPIView):
    permission_classes = [HasPermission("USER_VIEW")]

    def get(self, request):
        qs = services.get_users_queryset(TenantContext.get_current_tenant())
        search = request.query_params.get("search")
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(email__icontains=search))
        qs = qs.order_by("name")
        return api_success(paginate(request, qs, UserDto))

    def post(self, request):
        if not request.user.has_permission("USER_CREATE"):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)
        serializer = CreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.create_user(TenantContext.get_current_tenant(), serializer.validated_data)
        return api_success(UserDto(user).data)


class UserDetailView(BaseAPIView):
    permission_classes = [HasPermission("USER_VIEW")]

    def get(self, request, pk):
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        return api_success(UserDto(user).data)

    def put(self, request, pk):
        if not request.user.has_permission("USER_UPDATE"):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        serializer = UpdateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        for field in ["name", "phone", "active"]:
            if field in data:
                setattr(user, field, data[field])
        user.save()
        if "roleIds" in data or "roleName" in data:
            services.assign_role(user, data.get("roleIds"), data.get("roleName"))
        return api_success(UserDto(user).data)

    def delete(self, request, pk):
        """DELETE /users/{id} — gap confirmado: o frontend já chama isto, o
        backend anterior nunca teve o endpoint. Soft delete, distinto de
        disable (active=False continua reversível/separado)."""
        if not request.user.has_permission("USER_DISABLE"):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        user.deleted = True
        user.active = False
        user.save(update_fields=["deleted", "active"])
        return api_success()


class UserEnableView(BaseAPIView):
    permission_classes = [HasPermission("USER_DISABLE")]

    def patch(self, request, pk):
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        user.active = True
        user.save(update_fields=["active"])
        return api_success()


class UserDisableView(BaseAPIView):
    permission_classes = [HasPermission("USER_DISABLE")]

    def patch(self, request, pk):
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        user.active = False
        user.save(update_fields=["active"])
        return api_success()


class ChangePasswordView(BaseAPIView):
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not check_password(serializer.validated_data["currentPassword"], user.password):
            raise BusinessException("Senha atual incorreta")
        user.password = make_password(serializer.validated_data["newPassword"])
        user.save(update_fields=["password"])
        return api_success()


class ResetUserPasswordView(BaseAPIView):
    permission_classes = [HasPermission("USER_DISABLE")]

    def post(self, request, pk):
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        raw_password = services.reset_user_password(user)
        return api_success({"password": raw_password})


class SetUserChurchesView(BaseAPIView):
    permission_classes = [HasPermission("USER_CHURCH_TRANSFER")]

    def put(self, request, pk):
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        serializer = SetUserChurchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.transfer_user_church(user, serializer.validated_data["churchId"])
        return api_success(UserDto(user).data)


class SetUserCongregationsView(BaseAPIView):
    permission_classes = [HasPermission("USER_CHURCH_TRANSFER")]

    def put(self, request, pk):
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        serializer = SetUserCongregationsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.set_user_congregations(user, serializer.validated_data["congregationIds"])
        return api_success()


class SetAccessMainChurchView(BaseAPIView):
    """GET gated por USER_VIEW (leitura), PUT por USER_CHURCH_TRANSFER
    (contrato real do frontend: users.service.ts::getAccessMainChurch
    também lê este mesmo path)."""

    def get_permissions(self):
        if self.request.method == "GET":
            return [HasPermission("USER_VIEW")()]
        return [HasPermission("USER_CHURCH_TRANSFER")()]

    def get(self, request, pk):
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        return api_success({"accessMainChurch": user.access_main_church})

    def put(self, request, pk):
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        serializer = SetAccessMainChurchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.set_access_main_church(user, serializer.validated_data["accessMainChurch"])
        return api_success()


class AvailablePermissionsView(BaseAPIView):
    permission_classes = [HasPermission("USER_ROLE_MANAGE")]

    def get(self, request):
        permissions = services.get_available_permissions(request.user)
        data = [
            {"id": p.id, "name": p.name, "description": p.description, "category": p.category,
             "active": p.active, "system": p.system}
            for p in permissions
        ]
        return api_success(PermissionDto(data, many=True).data)


class UserPermissionsView(BaseAPIView):
    permission_classes = [HasPermission("USER_ROLE_MANAGE")]

    def get(self, request, pk):
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        return api_success(services.get_user_permissions(user))

    def put(self, request, pk):
        user = services.get_manageable_user(pk, TenantContext.get_current_tenant())
        names = request.data if isinstance(request.data, list) else []
        services.set_user_permissions(user, names, TenantContext.get_current_user_id())
        return api_success()
