from rest_framework import serializers

from .models import Church


class ChurchDto(serializers.ModelSerializer):
    zipCode = serializers.CharField(source="zip_code", allow_null=True, required=False)
    logoUrl = serializers.CharField(source="logo_url", allow_null=True, required=False)
    pastorId = serializers.IntegerField(source="pastor_id", allow_null=True, required=False)
    planId = serializers.IntegerField(source="plan_id", allow_null=True, read_only=True)
    planName = serializers.SerializerMethodField()

    class Meta:
        model = Church
        fields = [
            "id", "name", "city", "state", "address", "zipCode", "phone", "email",
            "cnpj", "logoUrl", "status", "pastorId", "planId", "planName",
        ]

    def get_planName(self, obj):
        return obj.plan.name if obj.plan_id else None


class CreateChurchSerializer(serializers.Serializer):
    name = serializers.CharField()
    city = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    state = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    address = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    zipCode = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    phone = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    email = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    cnpj = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    adminEmail = serializers.EmailField()
    adminName = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class UpdateChurchSerializer(serializers.Serializer):
    name = serializers.CharField(required=False)
    city = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    state = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    address = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    zipCode = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    phone = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    email = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    cnpj = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    logoUrl = serializers.CharField(required=False, allow_null=True, allow_blank=True)
