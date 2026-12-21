from django.urls import path

from . import views

urlpatterns = [
    path("", views.CongregationListView.as_view()),
    path("<int:pk>", views.CongregationDetailView.as_view()),
    path("<int:pk>/leaders", views.CongregationLeadersView.as_view()),
    path("<int:pk>/service-schedules", views.ServiceSchedulesView.as_view()),
]
