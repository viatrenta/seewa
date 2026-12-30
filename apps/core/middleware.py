"""Security middleware for rate-limiting authentication POST endpoints."""

from django.http import HttpResponse

from apps.core.security import is_rate_limited

AUTH_RATE_LIMITED_PATHS = (
    "/cuentas/login/",
    "/cuentas/signup/",
    "/cuentas/password/reset/",
)


class AuthRateLimitMiddleware:
    """Throttle repeated POST requests to login, signup, and password reset endpoints."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "POST" and any(request.path.startswith(p) for p in AUTH_RATE_LIMITED_PATHS):
            if is_rate_limited(request, "auth_post", limit=15, period_seconds=300, scope="ip"):
                return HttpResponse(
                    "Demasiados intentos de acceso. Por seguridad, espera unos minutos antes de reintentar.",
                    status=429,
                    content_type="text/plain; charset=utf-8",
                )
        return self.get_response(request)
