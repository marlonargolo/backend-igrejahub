from django.contrib import admin

from .models import FinancialAccount, FinancialCategory, FinancialTransaction, FinancialTransfer


@admin.register(FinancialAccount)
class FinancialAccountAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "church_id", "type", "current_balance_cents", "active")
    list_filter = ("type", "active")


@admin.register(FinancialTransaction)
class FinancialTransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "church_id", "account_id", "type", "amount_cents", "status", "transaction_date")
    list_filter = ("type", "status")
    date_hierarchy = "transaction_date"


admin.site.register(FinancialCategory)
admin.site.register(FinancialTransfer)
