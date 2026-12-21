from django.urls import path

from . import views

urlpatterns = [
    path("", views.ReportListView.as_view()),
    path("<int:pk>", views.ReportDetailView.as_view()),
    path("<int:pk>/download", views.ReportDownloadView.as_view()),
]
