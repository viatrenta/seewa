from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("buscar/", views.search_view, name="search"),
    path("privacidad/", views.privacy_view, name="privacy"),
    path("terminos/", views.terms_view, name="terms"),
    # Secciones planificadas para Fases 2-4 (evita enlaces rotos en Fase 1)
    path(
        "noticias/",
        views.coming_soon_view,
        {
            "section_title": "Noticias",
            "section_description": "Novedades breves y actualizadas sobre lanzamientos, giras y apariciones de BLACKPINK.",
            "phase_label": "Fase 2",
        },
        name="news_placeholder",
    ),
    path(
        "blog/",
        views.coming_soon_view,
        {
            "section_title": "Blog Editorial",
            "section_description": "Análisis de letras, teorías de videos musicales, crónicas y rankings de la comunidad.",
            "phase_label": "Fase 2",
        },
        name="blog_placeholder",
    ),
    path(
        "galeria/",
        views.coming_soon_view,
        {
            "section_title": "Galería Multimedia",
            "section_description": "Colección filtrable de fotos en WebP y videos destacados por integrante, año y era.",
            "phase_label": "Fase 3",
        },
        name="gallery_placeholder",
    ),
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
