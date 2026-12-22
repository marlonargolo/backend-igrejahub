from rest_framework import serializers

from .models import Congregation, CongregationLeader, ServiceSchedule


class CongregationDto(serializers.ModelSerializer):
    churchId = serializers.IntegerField(source="church_id")
    churchName = serializers.SerializerMethodField()
    pastorId = serializers.IntegerField(source="pastor_id", allow_null=True, required=False)
    pastorName = serializers.SerializerMethodField()
    imageUrl = serializers.CharField(source="image_url", allow_null=True, required=False)
    memberCount = serializers.SerializerMethodField()

    class Meta:
        model = Congregation
        fields = [
            "id", "churchId", "churchName", "name", "city", "state", "address",
            "pastorId", "pastorName", "imageUrl", "status", "latitude", "longitude",
            "memberCount",
        ]

    def get_churchName(self, obj):
        from apps.churches.models import Church

        return Church.objects.filter(id=obj.church_id).values_list("name", flat=True).first()

    def get_pastorName(self, obj):
        if not obj.pastor_id:
            return None
        from apps.members.models import Member

        return Member.objects.filter(id=obj.pastor_id).values_list("name", flat=True).first()

    def get_memberCount(self, obj):
        from apps.members.models import Member

        return Member.objects.filter(congregation_id=obj.id, deleted=False).count()


class CreateCongregationSerializer(serializers.Serializer):
    churchId = serializers.IntegerField(required=False, allow_null=True)
    name = serializers.CharField()
    city = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    state = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    address = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    pastorId = serializers.IntegerField(required=False, allow_null=True)
    status = serializers.ChoiceField(choices=["ACTIVE", "INACTIVE"], required=False)


class UpdateCongregationSerializer(serializers.Serializer):
    name = serializers.CharField(required=False)
    city = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    state = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    address = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    status = serializers.ChoiceField(choices=["ACTIVE", "INACTIVE"], required=False)
    pastorId = serializers.IntegerField(required=False, allow_null=True)


class CongregationLeaderDto(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = CongregationLeader
        fields = ["id", "name", "role", "avatar_url"]

    def get_name(self, obj):
        from apps.members.models import Member

        return Member.objects.filter(id=obj.member_id).values_list("name", flat=True).first()

    def get_avatar_url(self, obj):
        from apps.members.models import Member

        return Member.objects.filter(id=obj.member_id).values_list("avatar_url", flat=True).first()


class AddLeaderSerializer(serializers.Serializer):
    member_id = serializers.IntegerField()
    role = serializers.CharField()


class ServiceScheduleDto(serializers.ModelSerializer):
    class Meta:
        model = ServiceSchedule
        fields = ["id", "day", "time", "name"]


class AddServiceScheduleSerializer(serializers.Serializer):
    day = serializers.CharField()
    time = serializers.CharField()
    name = serializers.CharField()
