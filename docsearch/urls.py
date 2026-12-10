from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("api/documents/", views.documents, name="documents"),
    path("api/documents/upload/", views.upload, name="upload"),
    path("api/documents/<int:pk>/delete/", views.delete, name="delete"),
    path("documents/<int:pk>/file/", views.document_file, name="document_file"),
    path("api/search/", views.search, name="search"),
]
