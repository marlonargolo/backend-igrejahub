from rest_framework import serializers

from .models import FinancialAccount, FinancialCategory, FinancialTransaction, FinancialTransfer


def _church_name(church_id):
    if church_id is None:
        return None
    from apps.churches.models import Church

    return Church.objects.filter(id=church_id).values_list("name", flat=True).first()


def _congregation_name(congregation_id):
    if congregation_id is None:
        return None
    from apps.congregations.models import Congregation

    return Congregation.objects.filter(id=congregation_id).values_list("name", flat=True).first()


class FinancialAccountDto(serializers.ModelSerializer):
    churchId = serializers.IntegerField(source="church_id")
    churchName = serializers.SerializerMethodField()
    congregationId = serializers.IntegerField(source="congregation_id", allow_null=True)
    congregationName = serializers.SerializerMethodField()
    bankName = serializers.CharField(source="bank_name", allow_null=True, required=False)
    accountNumber = serializers.CharField(source="account_number", allow_null=True, required=False)
    initialBalance = serializers.SerializerMethodField()
    currentBalance = serializers.SerializerMethodField()

    class Meta:
        model = FinancialAccount
        fields = [
            "id", "churchId", "churchName", "congregationId", "congregationName", "name", "type",
            "bankName", "agency", "accountNumber", "initialBalance", "currentBalance", "active",
        ]

    def get_churchName(self, obj):
        return _church_name(obj.church_id)

    def get_congregationName(self, obj):
        return _congregation_name(obj.congregation_id)

    def get_initialBalance(self, obj):
        from .services import cents_to_reais

        return cents_to_reais(obj.initial_balance_cents)

    def get_currentBalance(self, obj):
        from .services import cents_to_reais

        return cents_to_reais(obj.current_balance_cents)


class CreateAccountSerializer(serializers.Serializer):
    # churchId só é usado quando o chamador é ROOT em modo global (ver
    # views.FinancialAccountListView.post); congregationId nunca vem do
    # corpo, mesmo se o frontend mandar — sempre o TenantContext atual.
    churchId = serializers.IntegerField(required=False, allow_null=True)
    congregationId = serializers.IntegerField(required=False, allow_null=True)
    name = serializers.CharField(error_messages={"required": "Nome é obrigatório"})
    type = serializers.CharField(error_messages={"required": "Tipo é obrigatório"})
    bankName = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    agency = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    accountNumber = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    initialBalance = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, default=0)
    active = serializers.BooleanField(required=False, default=True)


class UpdateAccountSerializer(serializers.Serializer):
    name = serializers.CharField(required=False)
    type = serializers.CharField(required=False)
    bankName = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    agency = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    accountNumber = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    active = serializers.BooleanField(required=False)


class FinancialCategoryDto(serializers.ModelSerializer):
    churchId = serializers.IntegerField(source="church_id", allow_null=True)

    class Meta:
        model = FinancialCategory
        fields = ["id", "churchId", "name", "type", "active"]


class CreateCategorySerializer(serializers.Serializer):
    # churchId só é respeitado quando o chamador é ROOT em modo global
    # (único caso em que faz sentido criar uma categoria global/null) — ver
    # services.create_category.
    churchId = serializers.IntegerField(required=False, allow_null=True)
    name = serializers.CharField(error_messages={"required": "Nome é obrigatório"})
    type = serializers.CharField(error_messages={"required": "Tipo é obrigatório"})


class UpdateCategorySerializer(serializers.Serializer):
    name = serializers.CharField(required=False)
    type = serializers.CharField(required=False)
    active = serializers.BooleanField(required=False)


class FinancialTransactionDto(serializers.ModelSerializer):
    churchId = serializers.IntegerField(source="church_id")
    congregationId = serializers.IntegerField(source="congregation_id", allow_null=True)
    memberId = serializers.IntegerField(source="member_id", allow_null=True)
    memberName = serializers.SerializerMethodField()
    accountId = serializers.IntegerField(source="account_id")
    accountName = serializers.SerializerMethodField()
    categoryId = serializers.IntegerField(source="category_id", allow_null=True)
    categoryName = serializers.SerializerMethodField()
    amount = serializers.SerializerMethodField()
    transactionDate = serializers.DateField(source="transaction_date")
    paymentMethod = serializers.CharField(source="payment_method", allow_null=True)
    approvedBy = serializers.IntegerField(source="approved_by", allow_null=True)
    confirmedAt = serializers.DateTimeField(source="confirmed_at", allow_null=True)
    cancelledAt = serializers.DateTimeField(source="cancelled_at", allow_null=True)
    attachmentUrl = serializers.CharField(source="attachment_url", allow_null=True)

    class Meta:
        model = FinancialTransaction
        fields = [
            "id", "churchId", "congregationId", "memberId", "memberName", "accountId", "accountName",
            "categoryId", "categoryName", "type", "description", "amount", "transactionDate", "status",
            "paymentMethod", "reference", "notes", "approvedBy", "confirmedAt", "cancelledAt",
            "attachmentUrl",
        ]

    def get_memberName(self, obj):
        if not obj.member_id:
            return None
        from apps.members.models import Member

        return Member.objects.filter(id=obj.member_id).values_list("name", flat=True).first()

    def get_accountName(self, obj):
        return FinancialAccount.objects.filter(id=obj.account_id).values_list("name", flat=True).first()

    def get_categoryName(self, obj):
        if not obj.category_id:
            return None
        return FinancialCategory.objects.filter(id=obj.category_id).values_list("name", flat=True).first()

    def get_amount(self, obj):
        from .services import cents_to_reais

        return cents_to_reais(obj.amount_cents)


class CreateTransactionSerializer(serializers.Serializer):
    accountId = serializers.IntegerField(error_messages={"required": "Conta é obrigatória"})
    categoryId = serializers.IntegerField(required=False, allow_null=True)
    memberId = serializers.IntegerField(required=False, allow_null=True)
    type = serializers.CharField(error_messages={"required": "Tipo é obrigatório"})
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, error_messages={"required": "Valor é obrigatório"})
    transactionDate = serializers.DateField(error_messages={"required": "Data é obrigatória"})
    paymentMethod = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    reference = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class UpdateTransactionSerializer(serializers.Serializer):
    categoryId = serializers.IntegerField(required=False, allow_null=True)
    memberId = serializers.IntegerField(required=False, allow_null=True)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)
    transactionDate = serializers.DateField(required=False)
    paymentMethod = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    reference = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class FinancialTransferDto(serializers.ModelSerializer):
    fromAccountId = serializers.IntegerField(source="from_account_id")
    fromAccountName = serializers.SerializerMethodField()
    fromChurchId = serializers.IntegerField(source="from_church_id")
    fromChurchName = serializers.SerializerMethodField()
    toAccountId = serializers.IntegerField(source="to_account_id")
    toAccountName = serializers.SerializerMethodField()
    toChurchId = serializers.IntegerField(source="to_church_id")
    toChurchName = serializers.SerializerMethodField()
    amount = serializers.SerializerMethodField()
    transferDate = serializers.DateField(source="transfer_date")

    class Meta:
        model = FinancialTransfer
        fields = [
            "id", "fromAccountId", "fromAccountName", "fromChurchId", "fromChurchName",
            "toAccountId", "toAccountName", "toChurchId", "toChurchName", "amount", "transferDate",
            "description", "status",
        ]

    def get_fromAccountName(self, obj):
        return FinancialAccount.objects.filter(id=obj.from_account_id).values_list("name", flat=True).first()

    def get_toAccountName(self, obj):
        return FinancialAccount.objects.filter(id=obj.to_account_id).values_list("name", flat=True).first()

    def get_fromChurchName(self, obj):
        return _church_name(obj.from_church_id)

    def get_toChurchName(self, obj):
        return _church_name(obj.to_church_id)

    def get_amount(self, obj):
        from .services import cents_to_reais

        return cents_to_reais(obj.amount_cents)


class CreateTransferSerializer(serializers.Serializer):
    fromAccountId = serializers.IntegerField(error_messages={"required": "Conta de origem é obrigatória"})
    toAccountId = serializers.IntegerField(error_messages={"required": "Conta de destino é obrigatória"})
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, error_messages={"required": "Valor é obrigatório"})
    transferDate = serializers.DateField(required=False)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True)
