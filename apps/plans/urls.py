from django.urls import path

from . import views

urlpatterns = [
    path("", views.PlanListView.as_view()),
    path("<int:pk>", views.PlanDetailView.as_view()),
]
