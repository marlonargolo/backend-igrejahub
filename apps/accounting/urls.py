from django.urls import path

from . import views

urlpatterns = [
    path("chart-of-accounts", views.ChartOfAccountListView.as_view()),
    path("chart-of-accounts/<int:pk>", views.ChartOfAccountDetailView.as_view()),

    path("journal-entries", views.JournalEntryListView.as_view()),
    path("journal-entries/<int:pk>", views.JournalEntryDetailView.as_view()),
    path("journal-entries/<int:pk>/post", views.JournalEntryPostView.as_view()),
    path("journal-entries/<int:pk>/cancel", views.JournalEntryCancelView.as_view()),

    path("reports/periods", views.AccountingPeriodListView.as_view()),
    path("reports/periods/<int:pk>/close", views.AccountingPeriodCloseView.as_view()),
    path("reports/periods/<int:pk>/reopen", views.AccountingPeriodReopenView.as_view()),
    path("reports/trial-balance", views.TrialBalanceView.as_view()),

    path("periods", views.AccountingPeriodListView.as_view()),
    path("periods/<int:pk>/close", views.AccountingPeriodCloseView.as_view()),
    path("periods/<int:pk>/reopen", views.AccountingPeriodReopenView.as_view()),

    path("trial-balance", views.TrialBalanceView.as_view()),
    path("income-statement", views.IncomeStatementView.as_view()),
    path("balance-sheet", views.BalanceSheetView.as_view()),
    path("overview", views.AccountingOverviewView.as_view()),
    path("export", views.AccountingExportView.as_view()),

    path("observations/<int:transaction_id>", views.AccountingObservationListView.as_view()),
    path("observations/<int:transaction_id>/<int:pk>", views.AccountingObservationDetailView.as_view()),

    path("transactions/<int:pk>/reconcile", views.ReconcileTransactionView.as_view()),
    path("transactions/<int:pk>/unreconcile", views.UnreconcileTransactionView.as_view()),
]
