from django.urls import path

from . import views

app_name = "wiki"

urlpatterns = [
    path("", views.wiki_home, name="home"),
    path("integrantes/<slug:slug>/", views.member_detail, name="member_detail"),
]
