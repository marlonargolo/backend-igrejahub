from django.urls import path

from . import views

urlpatterns = [
    path("", views.PermissionListView.as_view()),
    path("<int:pk>", views.PermissionDetailView.as_view()),
]
