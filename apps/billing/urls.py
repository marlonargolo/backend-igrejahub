from django.urls import path

from . import views

urlpatterns = [
    path("plans", views.PlansView.as_view()),
    path("subscription", views.SubscriptionView.as_view()),
    path("subscribe", views.SubscribeView.as_view()),
    path("change-plan", views.ChangePlanView.as_view()),
    path("cancel", views.CancelView.as_view()),
    path("usage", views.UsageView.as_view()),
]
