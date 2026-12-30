from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("buscar/", views.search_view, name="search"),
    path("privacidad/", views.privacy_view, name="privacy"),
    path("terminos/", views.terms_view, name="terms"),
    # Sección planificada para Fase 4 (evita enlaces rotos)
    path(
        "comunidad/",
        views.coming_soon_view,
        {
            "section_title": "Comunidad",
            "section_description": "Encuestas de la semana, torneos comunitarios de canciones, trivias y eventos en vivo.",
            "phase_label": "Fase 4",
        },
        name="community_placeholder",
    ),
]
