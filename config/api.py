"""Root Django Ninja API router for BLINK Community (seewa)."""

from ninja import NinjaAPI

from apps.editorial.api import router as editorial_router

api = NinjaAPI(
    title="BLINK Community API",
    version="1.0.0",
    description="API privada de ingesta editorial (n8n) para BLINK Community (seewa).",
    docs_url="/docs",
)

api.add_router("/news", editorial_router)
