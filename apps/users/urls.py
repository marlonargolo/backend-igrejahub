from django.urls import path

from . import views

urlpatterns = [
    path("", views.UserListView.as_view()),
    path("change-password", views.ChangePasswordView.as_view()),
    path("permissions/available", views.AvailablePermissionsView.as_view()),
    path("<int:pk>", views.UserDetailView.as_view()),
    path("<int:pk>/disable", views.UserDisableView.as_view()),
    path("<int:pk>/enable", views.UserEnableView.as_view()),
    path("<int:pk>/reset-password", views.ResetUserPasswordView.as_view()),
    path("<int:pk>/churches", views.SetUserChurchesView.as_view()),
    path("<int:pk>/congregations", views.SetUserCongregationsView.as_view()),
    path("<int:pk>/access-main-church", views.SetAccessMainChurchView.as_view()),
    path("<int:pk>/permissions", views.UserPermissionsView.as_view()),
]
