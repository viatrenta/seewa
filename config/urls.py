"""URL configuration for BLINK Community (seewa)."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from config.api import api

urlpatterns = [
    path(settings.DJANGO_ADMIN_URL, admin.site.urls),
    path("api/v1/", api.urls),
    path("cuentas/", include("allauth.urls")),
    path("cuenta/", include("apps.accounts.urls")),
    path("wiki/", include("apps.wiki.urls")),
    path("galeria/", include("apps.media_hub.urls")),
    path("comunidad/", include("apps.community.urls")),
    path("comunidad/", include("apps.engagement.urls")),
    path("", include("apps.editorial.urls")),
    path("", include("apps.core.urls")),
]

if settings.DEBUG and not settings.USE_R2:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
