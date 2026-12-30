from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("perfil/", views.profile_view, name="profile"),
    path("perfil/editar/", views.profile_edit_view, name="profile_edit"),
    path("bias/", views.select_bias_view, name="select_bias"),
]
