from django.db import models

from apps.common.models import BaseModel

ACCOUNT_TYPES = [
    ("ASSET", "ASSET"),
    ("LIABILITY", "LIABILITY"),
    ("EQUITY", "EQUITY"),
    ("REVENUE", "REVENUE"),
    ("EXPENSE", "EXPENSE"),
]

NORMAL_BALANCES = [("DEBIT", "DEBIT"), ("CREDIT", "CREDIT")]

JOURNAL_ENTRY_STATUSES = [("DRAFT", "DRAFT"), ("POSTED", "POSTED"), ("CANCELLED", "CANCELLED")]

PERIOD_STATUSES = [("OPEN", "OPEN"), ("CLOSED", "CLOSED")]


class ChartOfAccount(BaseModel):
    code = models.CharField(max_length=30)
    name = models.CharField(max_length=200)
    account_type = models.CharField(max_length=20, choices=ACCOUNT_TYPES)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="children"
    )
    level = models.IntegerField(default=1)
    normal_balance = models.CharField(max_length=10, choices=NORMAL_BALANCES)
    analytical = models.BooleanField(default=True)
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "chart_of_accounts"

    def __str__(self):
        return f"{self.code} - {self.name}"


class AccountingPeriod(BaseModel):
    name = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=10, choices=PERIOD_STATUSES, default="OPEN")

    class Meta:
        db_table = "accounting_periods"
        ordering = ["-start_date"]

    def __str__(self):
        return self.name


class JournalEntry(BaseModel):
    entry_number = models.CharField(max_length=20, db_index=True)
    entry_date = models.DateField()
    description = models.CharField(max_length=255, null=True, blank=True)
    reference = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(max_length=10, choices=JOURNAL_ENTRY_STATUSES, default="DRAFT")

    class Meta:
        db_table = "journal_entries"
        ordering = ["-entry_date", "-id"]

    def __str__(self):
        return self.entry_number


class JournalEntryLine(models.Model):
    journal_entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name="lines")
    account = models.ForeignKey(ChartOfAccount, on_delete=models.PROTECT, related_name="journal_lines")
    debit_cents = models.BigIntegerField(default=0)
    credit_cents = models.BigIntegerField(default=0)
    description = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = "journal_entry_lines"


class AccountingObservation(BaseModel):
    """Observação em uma transação financeira (apps.finance.models.FinancialTransaction),
    referenciada só por id — é de outro app, nunca FK real."""

    transaction_id = models.BigIntegerField(db_index=True)
    observation = models.TextField()
    created_by = models.BigIntegerField(null=True, blank=True)

    class Meta:
        db_table = "accounting_observations"
        ordering = ["-created_at"]
