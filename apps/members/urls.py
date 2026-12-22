from django.urls import path

from . import views

urlpatterns = [
    path("", views.MemberListView.as_view()),
    path("transfers", views.MemberTransfersView.as_view()),
    path("<int:pk>", views.MemberDetailView.as_view()),
    path("<int:pk>/transfer", views.MemberTransferView.as_view()),
    path("<int:pk>/avatar", views.MemberAvatarView.as_view()),
    path("<int:pk>/documents", views.MemberDocumentsView.as_view()),
    path("<int:pk>/documents/<int:document_id>", views.MemberDocumentDetailView.as_view()),
]
