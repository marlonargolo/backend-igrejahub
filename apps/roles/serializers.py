from rest_framework import serializers

from .models import Role


class RoleDto(serializers.ModelSerializer):
    permissionIds = serializers.SerializerMethodField()
    permissionNames = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ["id", "name", "description", "active", "system", "permissionIds", "permissionNames"]

    def get_permissionIds(self, obj):
        return list(obj.permissions.values_list("id", flat=True))

    def get_permissionNames(self, obj):
        return list(obj.permissions.values_list("name", flat=True))


class RoleAvailableDto(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["id", "name", "description"]


class CreateRoleSerializer(serializers.Serializer):
    name = serializers.CharField()
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    permissionIds = serializers.ListField(child=serializers.IntegerField(), required=False)


class UpdateRoleSerializer(serializers.Serializer):
    name = serializers.CharField(required=False)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    active = serializers.BooleanField(required=False)
    permissionIds = serializers.ListField(child=serializers.IntegerField(), required=False)
