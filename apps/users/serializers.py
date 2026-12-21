from rest_framework import serializers

from .models import User


class UserDto(serializers.ModelSerializer):
    organizationId = serializers.IntegerField(source="organization_id")
    organizationName = serializers.SerializerMethodField()
    churchId = serializers.IntegerField(source="church_id", allow_null=True)
    congregationId = serializers.IntegerField(source="congregation_id", allow_null=True)
    accessMainChurch = serializers.BooleanField(source="access_main_church")
    lastLoginAt = serializers.DateTimeField(source="last_login_at", allow_null=True)
    roles = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "name", "email", "phone", "organizationId", "organizationName", "active",
            "verified", "lastLoginAt", "churchId", "congregationId", "accessMainChurch",
            "roles", "permissions",
        ]

    def get_organizationName(self, obj):
        from apps.organizations.models import Organization

        return Organization.objects.filter(id=obj.organization_id).values_list("name", flat=True).first()

    def get_roles(self, obj):
        return obj.role_names()

    def get_permissions(self, obj):
        return sorted(obj.permission_names())


class CreateUserSerializer(serializers.Serializer):
    name = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6)
    phone = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    active = serializers.BooleanField(required=False, allow_null=True)
    roleIds = serializers.ListField(child=serializers.IntegerField(), required=False)
    roleName = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    congregationId = serializers.IntegerField(required=False, allow_null=True)


class UpdateUserSerializer(serializers.Serializer):
    name = serializers.CharField(required=False)
    phone = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    active = serializers.BooleanField(required=False)
    roleIds = serializers.ListField(child=serializers.IntegerField(), required=False)
    roleName = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class ChangePasswordSerializer(serializers.Serializer):
    currentPassword = serializers.CharField()
    newPassword = serializers.CharField(min_length=6)


class SetUserChurchSerializer(serializers.Serializer):
    churchId = serializers.IntegerField()


class SetUserCongregationsSerializer(serializers.Serializer):
    congregationIds = serializers.ListField(child=serializers.IntegerField())


class SetAccessMainChurchSerializer(serializers.Serializer):
    accessMainChurch = serializers.BooleanField()


class PermissionDto(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    description = serializers.CharField(allow_null=True)
    category = serializers.CharField(allow_null=True)
    active = serializers.BooleanField()
    system = serializers.BooleanField()
