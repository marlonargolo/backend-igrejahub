from rest_framework import serializers

from .models import Asset, AssetCategory


class AssetCategoryDto(serializers.ModelSerializer):
    parentId = serializers.IntegerField(source="parent_id", allow_null=True, required=False)
    depreciationRate = serializers.DecimalField(
        source="depreciation_rate", max_digits=5, decimal_places=2, allow_null=True, required=False
    )
    usefulLifeYears = serializers.IntegerField(source="useful_life_years", allow_null=True, required=False)

    class Meta:
        model = AssetCategory
        fields = [
            "id", "name", "description", "parentId", "depreciationRate",
            "usefulLifeYears", "active", "system",
        ]


class CreateAssetCategorySerializer(serializers.Serializer):
    name = serializers.CharField(error_messages={"required": "Nome é obrigatório"})
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    parentId = serializers.IntegerField(required=False, allow_null=True)
    depreciationRate = serializers.DecimalField(
        max_digits=5, decimal_places=2, required=False, allow_null=True
    )
    usefulLifeYears = serializers.IntegerField(required=False, allow_null=True)
    active = serializers.BooleanField(required=False)


class AssetDto(serializers.ModelSerializer):
    churchId = serializers.IntegerField(source="church_id")
    churchName = serializers.SerializerMethodField()
    congregationId = serializers.IntegerField(source="congregation_id", allow_null=True, required=False)
    congregationName = serializers.SerializerMethodField()
    categoryId = serializers.IntegerField(source="category_id")
    categoryName = serializers.SerializerMethodField()
    originalValue = serializers.SerializerMethodField()
    currentValue = serializers.SerializerMethodField()
    acquisitionDate = serializers.DateField(source="acquisition_date")
    responsibleMemberId = serializers.IntegerField(
        source="responsible_member_id", allow_null=True, required=False
    )
    responsibleMemberName = serializers.SerializerMethodField()
    responsibleUserId = serializers.IntegerField(
        source="responsible_user_id", allow_null=True, required=False
    )
    responsibleUserName = serializers.SerializerMethodField()
    serialNumber = serializers.CharField(source="serial_number", allow_null=True, required=False)
    warrantyEndDate = serializers.DateField(source="warranty_end_date", allow_null=True, required=False)

    class Meta:
        model = Asset
        fields = [
            "id", "churchId", "churchName", "congregationId", "congregationName", "code",
            "description", "categoryId", "categoryName", "originalValue", "currentValue",
            "acquisitionDate", "location", "responsibleMemberId", "responsibleMemberName",
            "responsibleUserId", "responsibleUserName", "status", "notes", "serialNumber",
            "manufacturer", "model", "warrantyEndDate",
        ]

    def get_churchName(self, obj):
        from apps.churches.models import Church

        return Church.objects.filter(id=obj.church_id).values_list("name", flat=True).first()

    def get_congregationName(self, obj):
        if not obj.congregation_id:
            return None
        from apps.congregations.models import Congregation

        return Congregation.objects.filter(id=obj.congregation_id).values_list("name", flat=True).first()

    def get_categoryName(self, obj):
        return obj.category.name if obj.category_id else None

    def get_originalValue(self, obj):
        return obj.original_value_cents / 100

    def get_currentValue(self, obj):
        return obj.current_value_cents / 100

    def get_responsibleMemberName(self, obj):
        if not obj.responsible_member_id:
            return None
        from apps.members.models import Member

        return Member.objects.filter(id=obj.responsible_member_id).values_list("name", flat=True).first()

    def get_responsibleUserName(self, obj):
        if not obj.responsible_user_id:
            return None
        from apps.users.models import User

        return User.objects.filter(id=obj.responsible_user_id).values_list("name", flat=True).first()


class CreateAssetSerializer(serializers.Serializer):
    churchId = serializers.IntegerField(required=False, allow_null=True)
    congregationId = serializers.IntegerField(required=False, allow_null=True)
    code = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    description = serializers.CharField(error_messages={"required": "Descrição é obrigatória"})
    categoryId = serializers.IntegerField(error_messages={"required": "Categoria é obrigatória"})
    originalValue = serializers.DecimalField(
        max_digits=14, decimal_places=2, error_messages={"required": "Valor original é obrigatório"}
    )
    acquisitionDate = serializers.DateField(
        error_messages={"required": "Data de aquisição é obrigatória"}
    )
    location = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    responsibleMemberId = serializers.IntegerField(required=False, allow_null=True)
    responsibleUserId = serializers.IntegerField(required=False, allow_null=True)
    status = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    serialNumber = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    manufacturer = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    model = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    warrantyEndDate = serializers.DateField(required=False, allow_null=True)

    def validate_originalValue(self, value):
        if value <= 0:
            raise serializers.ValidationError("Valor original deve ser positivo")
        return value


class UpdateAssetSerializer(CreateAssetSerializer):
    description = serializers.CharField(required=False)
    categoryId = serializers.IntegerField(required=False)
    originalValue = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)
    acquisitionDate = serializers.DateField(required=False)
    currentValue = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True)
