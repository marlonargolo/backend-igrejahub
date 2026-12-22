from rest_framework import serializers

from .models import Member, MemberDocument, MemberTransfer


class MemberDto(serializers.ModelSerializer):
    churchId = serializers.IntegerField(source="church_id")
    churchName = serializers.SerializerMethodField()
    congregationId = serializers.IntegerField(source="congregation_id", allow_null=True, required=False)
    congregationName = serializers.SerializerMethodField()
    rg = serializers.CharField(allow_null=True, required=False)
    cpf = serializers.CharField(allow_null=True, required=False)
    birthDate = serializers.DateField(source="birth_date", allow_null=True, required=False)
    maritalStatus = serializers.CharField(source="marital_status", allow_null=True, required=False)
    baptismDate = serializers.DateField(source="baptism_date", allow_null=True, required=False)
    memberSince = serializers.DateField(source="member_since", allow_null=True, required=False)
    avatarUrl = serializers.CharField(source="avatar_url", allow_null=True, required=False)

    class Meta:
        model = Member
        fields = [
            "id", "churchId", "churchName", "congregationId", "congregationName", "name",
            "email", "phone", "rg", "cpf", "birthDate", "gender", "maritalStatus", "profession",
            "baptismDate", "memberSince", "address", "notes", "avatarUrl", "cargo", "funcoes",
            "role", "status",
        ]

    def get_churchName(self, obj):
        from apps.churches.models import Church

        return Church.objects.filter(id=obj.church_id).values_list("name", flat=True).first()

    def get_congregationName(self, obj):
        if not obj.congregation_id:
            return None
        from apps.congregations.models import Congregation

        return Congregation.objects.filter(id=obj.congregation_id).values_list("name", flat=True).first()


class CreateMemberSerializer(serializers.Serializer):
    churchId = serializers.IntegerField(required=False, allow_null=True)
    congregationId = serializers.IntegerField(required=False, allow_null=True)
    name = serializers.CharField()
    email = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    phone = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    rg = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    cpf = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    birthDate = serializers.DateField(required=False, allow_null=True)
    gender = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    maritalStatus = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    profession = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    baptismDate = serializers.DateField(required=False, allow_null=True)
    memberSince = serializers.DateField(required=False, allow_null=True)
    address = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    cargo = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    funcoes = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    role = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    status = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class UpdateMemberSerializer(CreateMemberSerializer):
    churchId = serializers.IntegerField(required=False)
    name = serializers.CharField(required=False)


class MemberDocumentDto(serializers.ModelSerializer):
    memberId = serializers.IntegerField(source="member_id")
    documentType = serializers.CharField(source="doc_type")
    fileName = serializers.CharField(source="file_name")
    fileUrl = serializers.CharField(source="file_url")
    fileType = serializers.CharField(source="file_type", allow_null=True, required=False)
    fileSize = serializers.IntegerField(source="file_size")
    uploadedBy = serializers.IntegerField(source="uploaded_by", allow_null=True, required=False)
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = MemberDocument
        fields = [
            "id", "memberId", "documentType", "fileName", "fileUrl", "fileType",
            "fileSize", "uploadedBy", "createdAt",
        ]


class TransferMemberSerializer(serializers.Serializer):
    toCongregationId = serializers.IntegerField(required=False, allow_null=True)
    reason = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class MemberTransferDto(serializers.ModelSerializer):
    memberId = serializers.IntegerField(source="member_id")
    memberName = serializers.SerializerMethodField()
    fromCongregationId = serializers.IntegerField(source="from_congregation_id", allow_null=True)
    fromCongregationName = serializers.SerializerMethodField()
    toCongregationId = serializers.IntegerField(source="to_congregation_id", allow_null=True)
    toCongregationName = serializers.SerializerMethodField()
    transferredAt = serializers.DateTimeField(source="transferred_at")

    class Meta:
        model = MemberTransfer
        fields = [
            "id", "memberId", "memberName", "fromCongregationId", "fromCongregationName",
            "toCongregationId", "toCongregationName", "reason", "transferredAt",
        ]

    def get_memberName(self, obj):
        return Member.objects.filter(id=obj.member_id).values_list("name", flat=True).first() or "—"

    def get_fromCongregationName(self, obj):
        if not obj.from_congregation_id:
            return None
        from apps.congregations.models import Congregation

        return Congregation.objects.filter(id=obj.from_congregation_id).values_list("name", flat=True).first()

    def get_toCongregationName(self, obj):
        if obj.to_congregation_id is None:
            return "Sede"
        from apps.congregations.models import Congregation

        return Congregation.objects.filter(id=obj.to_congregation_id).values_list("name", flat=True).first() or "—"
