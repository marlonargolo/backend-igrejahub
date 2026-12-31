from django.urls import path

from . import views

urlpatterns = [
    path("accounts", views.FinancialAccountListView.as_view()),
    path("accounts/active", views.FinancialAccountActiveView.as_view()),
    path("accounts/by-unit", views.FinancialAccountByUnitView.as_view()),
    path("accounts/<int:pk>", views.FinancialAccountDetailView.as_view()),
    path("categories", views.FinancialCategoryListView.as_view()),
    path("categories/active", views.FinancialCategoryActiveView.as_view()),
    path("categories/<int:pk>", views.FinancialCategoryDetailView.as_view()),
    path("transactions", views.FinancialTransactionListView.as_view()),
    path("transactions/member/<int:member_id>", views.FinancialTransactionsByMemberView.as_view()),
    path("transactions/<int:pk>", views.FinancialTransactionDetailView.as_view()),
    path("transactions/<int:pk>/confirm", views.FinancialTransactionConfirmView.as_view()),
    path("transactions/<int:pk>/cancel", views.FinancialTransactionCancelView.as_view()),
    path("transactions/<int:pk>/attachment", views.FinancialTransactionAttachmentView.as_view()),
    path("transfers", views.FinancialTransferListView.as_view()),
    path("summary", views.FinancialSummaryView.as_view()),
]
