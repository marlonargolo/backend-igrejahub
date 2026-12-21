from rest_framework import serializers

from .models import AccountingObservation, AccountingPeriod, ChartOfAccount, JournalEntry, JournalEntryLine


class ChartOfAccountDto(serializers.ModelSerializer):
    accountType = serializers.CharField(source="account_type")
    parentId = serializers.IntegerField(source="parent_id", allow_null=True, required=False)
    normalBalance = serializers.CharField(source="normal_balance")

    class Meta:
        model = ChartOfAccount
        fields = ["id", "code", "name", "accountType", "parentId", "level", "normalBalance", "analytical", "active"]


class CreateChartOfAccountSerializer(serializers.Serializer):
    code = serializers.CharField()
    name = serializers.CharField()
    accountType = serializers.ChoiceField(choices=[c[0] for c in ChartOfAccount._meta.get_field("account_type").choices])
    parentId = serializers.IntegerField(required=False, allow_null=True)
    normalBalance = serializers.ChoiceField(choices=["DEBIT", "CREDIT"])
    analytical = serializers.BooleanField(required=False, default=True)
    active = serializers.BooleanField(required=False, default=True)


class UpdateChartOfAccountSerializer(serializers.Serializer):
    code = serializers.CharField(required=False)
    name = serializers.CharField(required=False)
    accountType = serializers.ChoiceField(
        choices=[c[0] for c in ChartOfAccount._meta.get_field("account_type").choices], required=False
    )
    parentId = serializers.IntegerField(required=False, allow_null=True)
    normalBalance = serializers.ChoiceField(choices=["DEBIT", "CREDIT"], required=False)
    analytical = serializers.BooleanField(required=False)
    active = serializers.BooleanField(required=False)


class JournalEntryLineDto(serializers.ModelSerializer):
    accountId = serializers.IntegerField(source="account_id")
    debitCents = serializers.IntegerField(source="debit_cents")
    creditCents = serializers.IntegerField(source="credit_cents")

    class Meta:
        model = JournalEntryLine
        fields = ["id", "accountId", "debitCents", "creditCents", "description"]


class JournalEntryLineInputSerializer(serializers.Serializer):
    accountId = serializers.IntegerField()
    debitCents = serializers.IntegerField(required=False, default=0, min_value=0)
    creditCents = serializers.IntegerField(required=False, default=0, min_value=0)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class CreateJournalEntrySerializer(serializers.Serializer):
    entryDate = serializers.DateField()
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    reference = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    lines = JournalEntryLineInputSerializer(many=True)

    def validate_lines(self, value):
        if not value:
            raise serializers.ValidationError("É necessário informar ao menos uma linha de lançamento")
        return value


class JournalEntryDto(serializers.ModelSerializer):
    organizationId = serializers.IntegerField(source="organization_id")
    entryNumber = serializers.CharField(source="entry_number")
    entryDate = serializers.DateField(source="entry_date")
    totalDebit = serializers.SerializerMethodField()
    totalCredit = serializers.SerializerMethodField()
    lines = serializers.SerializerMethodField()

    class Meta:
        model = JournalEntry
        fields = [
            "id", "organizationId", "entryNumber", "entryDate", "description",
            "status", "totalDebit", "totalCredit", "lines", "reference",
        ]

    def get_totalDebit(self, obj):
        return sum(line.debit_cents for line in obj.lines.all())

    def get_totalCredit(self, obj):
        return sum(line.credit_cents for line in obj.lines.all())

    def get_lines(self, obj):
        return JournalEntryLineDto(obj.lines.all(), many=True).data


class AccountingPeriodDto(serializers.ModelSerializer):
    organizationId = serializers.IntegerField(source="organization_id")
    startDate = serializers.DateField(source="start_date")
    endDate = serializers.DateField(source="end_date")

    class Meta:
        model = AccountingPeriod
        fields = ["id", "organizationId", "name", "startDate", "endDate", "status"]


class CreateAccountingPeriodSerializer(serializers.Serializer):
    name = serializers.CharField()
    startDate = serializers.DateField()
    endDate = serializers.DateField()

    def validate(self, attrs):
        if attrs["endDate"] < attrs["startDate"]:
            raise serializers.ValidationError("A data final não pode ser anterior à data inicial")
        return attrs


class AccountingObservationReadDto(serializers.ModelSerializer):
    """GET usa snake_case propositalmente (contrato específico do frontend)."""

    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AccountingObservation
        fields = ["id", "transaction_id", "observation", "created_at", "updated_at", "created_by_name"]

    def get_created_by_name(self, obj):
        if not obj.created_by:
            return None
        from apps.users.models import User

        user = User.objects.filter(id=obj.created_by).values("name", "email").first()
        if not user:
            return None
        return user.get("name") or user.get("email")


class AccountingObservationWriteDto(serializers.ModelSerializer):
    transactionId = serializers.IntegerField(source="transaction_id")

    class Meta:
        model = AccountingObservation
        fields = ["id", "transactionId", "observation"]


class CreateObservationSerializer(serializers.Serializer):
    observation = serializers.CharField()


class UpdateObservationSerializer(serializers.Serializer):
    observation = serializers.CharField()


class ExportSerializer(serializers.Serializer):
    format = serializers.ChoiceField(choices=["csv"], required=False, default="csv")
    startDate = serializers.DateField(required=False, allow_null=True)
    endDate = serializers.DateField(required=False, allow_null=True)
