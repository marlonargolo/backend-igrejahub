from rest_framework import serializers

from .models import Permission


class PermissionDto(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "name", "description", "category", "active", "system"]


class CreatePermissionSerializer(serializers.Serializer):
    name = serializers.CharField()
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    category = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class UpdatePermissionSerializer(serializers.Serializer):
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    category = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    active = serializers.BooleanField(required=False)
