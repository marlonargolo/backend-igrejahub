from rest_framework import serializers


class AuditLogDto(serializers.Serializer):
    """Contrato real do frontend (admin.service.ts::AuditLogEntry): a chave
    é `entity` (não `entityType`), e inclui userName/churchName/description
    derivados (ausentes do model, que só guarda os ids)."""

    id = serializers.IntegerField()
    organizationId = serializers.IntegerField(source="organization_id")
    churchId = serializers.IntegerField(source="church_id", allow_null=True)
    churchName = serializers.SerializerMethodField()
    userId = serializers.IntegerField(source="user_id", allow_null=True)
    userEmail = serializers.CharField(source="user_email", allow_null=True)
    userName = serializers.SerializerMethodField()
    action = serializers.CharField()
    entity = serializers.CharField(source="entity_type")
    entityId = serializers.IntegerField(source="entity_id", allow_null=True)
    description = serializers.SerializerMethodField()
    oldValues = serializers.JSONField(source="old_values", allow_null=True)
    newValues = serializers.JSONField(source="new_values", allow_null=True)
    ip = serializers.CharField(allow_null=True)
    userAgent = serializers.CharField(source="user_agent", allow_null=True)
    createdAt = serializers.DateTimeField(source="created_at")

    def get_userName(self, obj):
        if not obj.user_id:
            return None
        from apps.users.models import User

        return User.objects.filter(id=obj.user_id).values_list("name", flat=True).first() or obj.user_email

    def get_churchName(self, obj):
        if not obj.church_id:
            return None
        from apps.churches.models import Church

        return Church.objects.filter(id=obj.church_id).values_list("name", flat=True).first()

    def get_description(self, obj):
        if obj.entity_id is not None:
            return f"{obj.entity_type} #{obj.entity_id}"
        return obj.entity_type
