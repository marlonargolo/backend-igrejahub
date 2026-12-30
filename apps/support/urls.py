from django.urls import path

from . import views

urlpatterns = [
    path("", views.SupportTicketListView.as_view()),
    path("<int:pk>", views.SupportTicketDetailView.as_view()),
    path("<int:pk>/messages", views.SupportTicketMessagesView.as_view()),
    path("<int:pk>/close", views.SupportTicketCloseView.as_view()),
]
