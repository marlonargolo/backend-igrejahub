from django.urls import path

from apps.modules import views as module_views

from . import views

urlpatterns = [
    path("", views.ChurchListView.as_view()),
    path("my", views.MyChurchView.as_view()),
    path("<int:pk>", views.ChurchDetailView.as_view()),
    path("<int:pk>/logo", views.ChurchLogoView.as_view()),
    path("<int:pk>/congregations", views.ChurchCongregationsView.as_view()),
    path("<int:pk>/plan", views.ChurchPlanView.as_view()),
    path("<int:pk>/status", views.ChurchStatusView.as_view()),
    path("<int:pk>/modules", module_views.ChurchModulesView.as_view()),
    path("<int:pk>/modules/<int:module_id>", module_views.ChurchModuleToggleView.as_view()),
]
