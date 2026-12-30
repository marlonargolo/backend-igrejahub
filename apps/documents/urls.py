from django.urls import path

from . import views

urlpatterns = [
    path("", views.DocumentListView.as_view()),
    path("<int:pk>", views.DocumentDetailView.as_view()),
    path("<int:pk>/download", views.DocumentDownloadView.as_view()),
]
