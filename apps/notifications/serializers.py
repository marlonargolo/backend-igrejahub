from rest_framework import serializers

from .models import Notification


class NotificationDto(serializers.ModelSerializer):
    churchId = serializers.IntegerField(source="church_id", allow_null=True, required=False)
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = Notification
        fields = ["id", "churchId", "title", "body", "type", "read", "link", "createdAt"]
