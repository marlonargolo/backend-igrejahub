from django.urls import path

from . import views

urlpatterns = [
    path("", views.AssetCategoryListView.as_view()),
    path("<int:pk>", views.AssetCategoryDetailView.as_view()),
]
