from django.conf import settings


def site_context(request):
    """Variables globales disponibles en todos los templates."""
    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_TAGLINE": settings.SITE_TAGLINE,
    }
