from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("buscar/", views.search_view, name="search"),
    path("privacidad/", views.privacy_view, name="privacy"),
    path("terminos/", views.terms_view, name="terms"),
]
