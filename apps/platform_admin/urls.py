from django.urls import path

from . import views

urlpatterns = [
    path("stats", views.AdminStatsView.as_view()),
    path("churches", views.AdminChurchesView.as_view()),
    path("churches/<int:pk>/congregations", views.AdminChurchCongregationsView.as_view()),
    path("churches/<int:pk>/users", views.AdminChurchUsersView.as_view()),
    path("churches/<int:pk>/stats", views.AdminChurchStatsView.as_view()),
    path("settings", views.AdminSettingsView.as_view()),
    path("settings/<str:key>", views.AdminSettingUpdateView.as_view()),
]
