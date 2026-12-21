from rest_framework import serializers

from .models import Organization


class OrganizationDto(serializers.ModelSerializer):
    legalName = serializers.CharField(source="legal_name", allow_null=True, required=False)
    zipCode = serializers.CharField(source="zip_code", allow_null=True, required=False)
    logoUrl = serializers.CharField(source="logo_url", allow_null=True, required=False)
    trialEndDate = serializers.DateField(source="trial_end_date", allow_null=True, required=False)
    subscriptionEndDate = serializers.DateField(source="subscription_end_date", allow_null=True, required=False)

    class Meta:
        model = Organization
        fields = [
            "id", "name", "legalName", "cnpj", "email", "phone", "address", "city", "state",
            "zipCode", "country", "logoUrl", "plan", "active", "trialEndDate", "subscriptionEndDate",
        ]


class CreateOrganizationSerializer(serializers.Serializer):
    name = serializers.CharField()
    legalName = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    cnpj = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    email = serializers.EmailField(required=False, allow_null=True, allow_blank=True)
    phone = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    address = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    city = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    state = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    zipCode = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    country = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class UpdateOrganizationSerializer(CreateOrganizationSerializer):
    name = serializers.CharField(required=False)
    logoUrl = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    plan = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    active = serializers.BooleanField(required=False)
