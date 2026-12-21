from rest_framework import serializers


class SubscribeSerializer(serializers.Serializer):
    planId = serializers.IntegerField()
    paymentMethodToken = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class ChangePlanSerializer(serializers.Serializer):
    planId = serializers.IntegerField()


class CancelSerializer(serializers.Serializer):
    atPeriodEnd = serializers.BooleanField(required=False, default=True)
