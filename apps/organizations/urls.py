from django.urls import path

from . import views

urlpatterns = [
    path("", views.OrganizationListView.as_view()),
    path("current", views.CurrentOrganizationView.as_view()),
    path("<int:pk>", views.OrganizationDetailView.as_view()),
]
