"""Lightweight cache-backed rate limiting and anti-spam helpers for BLINK Community."""

import json
from functools import wraps

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse


def get_client_ip(request) -> str:
    """Extract client IP safely behind Cloudflare / Nginx Reverse Proxy."""
    cf_ip = request.META.get("HTTP_CF_CONNECTING_IP")
    if cf_ip:
        return cf_ip.strip()
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def is_rate_limited(request, key_prefix: str, limit: int, period_seconds: int, scope: str = "ip_or_user") -> bool:
    """Increment sliding-window counter in Django cache and return True if limit exceeded."""
    if not getattr(settings, "RATE_LIMIT_ENABLED", True):
        return False

    if scope == "ip_or_user" and getattr(request, "user", None) and request.user.is_authenticated:
        identity = f"u:{request.user.pk}"
    else:
        identity = f"ip:{get_client_ip(request)}"

    cache_key = f"rl:{key_prefix}:{identity}"
    current = cache.get(cache_key)
    if current is None:
        cache.set(cache_key, 1, timeout=period_seconds)
        return False
    if current >= limit:
        return True
    try:
        cache.incr(cache_key)
    except ValueError:
        cache.set(cache_key, current + 1, timeout=period_seconds)
    return False


def rate_limit(key_prefix: str, limit: int, period_seconds: int = 60, scope: str = "ip_or_user"):
    """View decorator returning HTTP 429 (with HTMX toast header when applicable)."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if is_rate_limited(request, key_prefix, limit, period_seconds, scope=scope):
                response = HttpResponse(
                    "Demasiadas solicitudes en poco tiempo. Espera unos segundos e inténtalo de nuevo.",
                    status=429,
                    content_type="text/plain; charset=utf-8",
                )
                if getattr(request, "htmx", False):
                    response["HX-Trigger"] = json.dumps(
                        {
                            "showToast": {
                                "message": "Has realizado demasiadas acciones seguidas. Espera un momento.",
                                "level": "warning",
                            }
                        }
                    )
                return response
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


def is_honeypot_triggered(request, field_name: str = "website_hp") -> bool:
    """Return True if a hidden anti-spam honeypot field was filled by a bot."""
    return bool((request.POST.get(field_name) or "").strip())
