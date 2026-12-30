from rest_framework import serializers

from .models import ReportJob


class ReportJobDto(serializers.ModelSerializer):
    fileUrl = serializers.CharField(source="file_url", allow_null=True, required=False)
    errorMessage = serializers.CharField(source="error_message", allow_null=True, required=False)
    requestedBy = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source="created_at")
    completedAt = serializers.DateTimeField(source="completed_at", allow_null=True, required=False)
    expiresAt = serializers.DateTimeField(source="expires_at")

    class Meta:
        model = ReportJob
        fields = [
            "id", "name", "type", "format", "status", "filters",
            "fileUrl", "errorMessage", "requestedBy", "createdAt", "completedAt", "expiresAt",
        ]

    def get_requestedBy(self, obj):
        from apps.users.models import User

        user = User.objects.filter(id=obj.user_id).values("name", "email").first()
        if not user:
            return None
        return user.get("name") or user.get("email")


class CreateReportSerializer(serializers.Serializer):
    name = serializers.CharField()
    type = serializers.CharField()
    format = serializers.CharField()
    filters = serializers.JSONField(required=False, allow_null=True)
