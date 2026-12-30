from django.conf import settings
from django.db.utils import OperationalError, ProgrammingError

from apps.community.models import LiveEvent


def site_context(request):
    """Variables globales disponibles en todos los templates."""
    try:
        active_live_event = (
            LiveEvent.objects.filter(is_active=True).order_by("starts_at").first()
        )
    except (OperationalError, ProgrammingError):
        active_live_event = None

    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_TAGLINE": settings.SITE_TAGLINE,
        "ACTIVE_LIVE_EVENT": active_live_event,
    }
