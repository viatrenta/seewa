"""URL configuration for BLINK Community (seewa)."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from apps.community.views import schedule_calendar_view
from apps.core.sitemaps import SITEMAPS
from apps.core.views import robots_txt_view
from config.api import api

urlpatterns = [
    path(settings.DJANGO_ADMIN_URL, admin.site.urls),
    path("api/v1/", api.urls),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("robots.txt", robots_txt_view, name="robots_txt"),
    path("calendario/", schedule_calendar_view, name="schedule_calendar"),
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
