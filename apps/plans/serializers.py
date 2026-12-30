from rest_framework import serializers

from .models import Plan


class PlanDto(serializers.ModelSerializer):
    maxUsers = serializers.IntegerField(source="max_users")
    maxCongregations = serializers.IntegerField(source="max_congregations")
    maxMembers = serializers.IntegerField(source="max_members")

    class Meta:
        model = Plan
        fields = [
            "id", "name", "description", "price",
            "maxUsers", "maxCongregations", "maxMembers",
            "features", "active", "system",
        ]


class CreatePlanSerializer(serializers.Serializer):
    name = serializers.CharField()
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    maxUsers = serializers.IntegerField(required=False)
    maxCongregations = serializers.IntegerField(required=False)
    maxMembers = serializers.IntegerField(required=False)
    features = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    active = serializers.BooleanField(required=False)
    system = serializers.BooleanField(required=False)


class UpdatePlanSerializer(CreatePlanSerializer):
    name = serializers.CharField(required=False)
