from rest_framework import serializers


class AuditLogDto(serializers.Serializer):
    id = serializers.IntegerField()
    organizationId = serializers.IntegerField(source="organization_id")
    churchId = serializers.IntegerField(source="church_id", allow_null=True)
    userId = serializers.IntegerField(source="user_id", allow_null=True)
    userEmail = serializers.CharField(source="user_email", allow_null=True)
    action = serializers.CharField()
    entityType = serializers.CharField(source="entity_type")
    entityId = serializers.IntegerField(source="entity_id", allow_null=True)
    oldValues = serializers.JSONField(source="old_values", allow_null=True)
    newValues = serializers.JSONField(source="new_values", allow_null=True)
    ip = serializers.CharField(allow_null=True)
    userAgent = serializers.CharField(source="user_agent", allow_null=True)
    createdAt = serializers.DateTimeField(source="created_at")
