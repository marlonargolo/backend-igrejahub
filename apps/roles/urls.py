from django.urls import path

from . import views

urlpatterns = [
    path("", views.RoleListView.as_view()),
    path("available", views.RoleAvailableView.as_view()),
    path("<int:pk>", views.RoleDetailView.as_view()),
]
