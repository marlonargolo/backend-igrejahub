from django.urls import path

from . import views

urlpatterns = [
    path("", views.ModuleCatalogView.as_view()),
]
