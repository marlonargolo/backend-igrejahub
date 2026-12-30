from django.contrib import admin

from .models import AccountingObservation, AccountingPeriod, ChartOfAccount, JournalEntry, JournalEntryLine

admin.site.register(ChartOfAccount)
admin.site.register(AccountingPeriod)
admin.site.register(JournalEntry)
admin.site.register(JournalEntryLine)
admin.site.register(AccountingObservation)
