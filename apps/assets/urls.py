from django.urls import path

from . import views

urlpatterns = [
    path("", views.AssetListView.as_view()),
    path("<int:pk>", views.AssetDetailView.as_view()),
    path("<int:pk>/write-off", views.AssetWriteOffView.as_view()),
]
