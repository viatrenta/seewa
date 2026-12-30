from django.urls import path

from . import views

app_name = "media_hub"

urlpatterns = [
    path("", views.gallery_list_view, name="gallery_list"),
    path("<slug:slug>/", views.media_detail_view, name="media_detail"),
]
