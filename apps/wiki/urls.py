from django.urls import path

from . import views

app_name = "wiki"

urlpatterns = [
    path("", views.wiki_home, name="home"),
    path("integrantes/<slug:slug>/", views.member_detail, name="member_detail"),
    path("eras/<slug:slug>/", views.era_detail, name="era_detail"),
    path("discografia/", views.discography_list, name="discography"),
    path("discografia/<slug:slug>/", views.album_detail, name="album_detail"),
    path("canciones/<slug:slug>/", views.song_detail, name="song_detail"),
]
