from django.db import models

from apps.common.models import BaseModel


class FinancialAccount(BaseModel):
    """churchId/congregationId são BigIntegerField simples (nunca ForeignKey),
    mesma convenção do backend anterior (entidades Java com Long, sem
    relacionamento JPA) seguida em todo o resto do port."""

    church_id = models.BigIntegerField()
    congregation_id = models.BigIntegerField(null=True, blank=True)
    name = models.CharField(max_length=200)
    type = models.CharField(max_length=30)
    bank_name = models.CharField(max_length=100, null=True, blank=True)
    agency = models.CharField(max_length=20, null=True, blank=True)
    account_number = models.CharField(max_length=30, null=True, blank=True)
    # Dinheiro sempre em centavos (inteiro) — nunca Decimal/float na coluna,
    # só na borda do serializer (ver services.cents_to_reais/reais_to_cents).
    initial_balance_cents = models.BigIntegerField(default=0)
    current_balance_cents = models.BigIntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "financial_accounts"

    def __str__(self):
        return self.name


class FinancialCategory(BaseModel):
    # church_id nulo = categoria global da organização, visível a todas as
    # Igrejas (regra de visibilidade em services.get_categories_queryset).
    church_id = models.BigIntegerField(null=True, blank=True)
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=20)
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "financial_categories"

    def __str__(self):
        return self.name


class FinancialTransaction(BaseModel):
    church_id = models.BigIntegerField()
    congregation_id = models.BigIntegerField(null=True, blank=True)
    member_id = models.BigIntegerField(null=True, blank=True)
    account_id = models.BigIntegerField()
    category_id = models.BigIntegerField(null=True, blank=True)
    type = models.CharField(max_length=20)
    description = models.CharField(max_length=255, null=True, blank=True)
    amount_cents = models.BigIntegerField()
    transaction_date = models.DateField()
    # PENDING (padrão, ainda não afeta saldo) -> CONFIRMED/CANCELLED.
    status = models.CharField(max_length=20, default="PENDING")
    payment_method = models.CharField(max_length=30, null=True, blank=True)
    reference = models.CharField(max_length=100, null=True, blank=True)
    notes = models.TextField(null=True, blank=True)
    approved_by = models.BigIntegerField(null=True, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    attachment_url = models.CharField(max_length=500, null=True, blank=True)
    # Usado pelo app accounting (conciliação bancária) via import tardio.
    reconciled = models.BooleanField(default=False)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    reconciled_by = models.BigIntegerField(null=True, blank=True)

    class Meta:
        db_table = "financial_transactions"
        ordering = ["-transaction_date", "-id"]

    def __str__(self):
        return f"{self.type} {self.amount_cents}"


class FinancialTransfer(BaseModel):
    from_account_id = models.BigIntegerField()
    to_account_id = models.BigIntegerField()
    # Denormalizado a partir das contas no momento da criação: evita joins
    # para exibir e barra transferência entre Igrejas diferentes sem depender
    # de lookup adicional (ver services.create_transfer).
    from_church_id = models.BigIntegerField()
    to_church_id = models.BigIntegerField()
    amount_cents = models.BigIntegerField()
    transfer_date = models.DateField()
    description = models.CharField(max_length=255, null=True, blank=True)
    # Transferências são confirmadas no ato da criação (débito+crédito
    # acontecem na criação, diferente de uma transação comum).
    status = models.CharField(max_length=20, default="CONFIRMED")

    class Meta:
        db_table = "financial_transfers"
        ordering = ["-transfer_date", "-id"]
