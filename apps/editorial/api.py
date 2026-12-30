"""Django Ninja API router for n8n news ingestion."""

import hmac
from datetime import datetime
from typing import Literal, Optional

from django.conf import settings
from django.db import IntegrityError
from django.db.models import Q
from django.utils.text import slugify
from ninja import Router, Schema
from ninja.security import APIKeyHeader, HttpBearer

from apps.core.security import is_rate_limited
from apps.wiki.models import Member

from .models import Category, NewsArticle, Tag
from .services import download_and_convert_image


def _verify_api_key(candidate: str | None) -> bool:
    expected = (getattr(settings, "N8N_API_KEY", "") or "").strip()
    if not expected or not candidate:
        return False
    return hmac.compare_digest(candidate.strip(), expected)


class N8nApiKeyHeader(APIKeyHeader):
    param_name = "X-API-Key"

    def authenticate(self, request, key):
        return key if _verify_api_key(key) else None


class N8nBearerAuth(HttpBearer):
    def authenticate(self, request, token):
        return token if _verify_api_key(token) else None


router = Router(tags=["n8n Ingest"])


class NewsIngestIn(Schema):
    title: str
    body: str
    summary: str = ""
    source_name: str = ""
    source_url: Optional[str] = None
    featured_image_url: Optional[str] = None
    original_published_at: Optional[datetime] = None
    status: Literal["draft", "published"] = "draft"
    is_featured: bool = False
    category_slug: Optional[str] = None
    tags: list[str] = []
    related_members: list[str] = []


class NewsIngestOut(Schema):
    created: bool
    duplicate: bool
    id: int
    slug: str
    status: str
    image_downloaded: bool
    image_warning: Optional[str] = None
    message: str


class RateLimitOut(Schema):
    detail: str


@router.post(
    "/ingest/",
    auth=[N8nApiKeyHeader(), N8nBearerAuth()],
    response={200: NewsIngestOut, 201: NewsIngestOut, 429: RateLimitOut},
    summary="Ingestar noticia desde n8n",
    description=(
        "Crea una noticia en borrador (o publicada) con idempotencia por source_url "
        "y descarga tolerante a fallos de la imagen destacada convertida a WebP."
    ),
)
def ingest_news(request, payload: NewsIngestIn):
    if is_rate_limited(request, "n8n_ingest", limit=60, period_seconds=60, scope="ip"):
        return 429, RateLimitOut(detail="Rate limit excedido para la API de ingesta.")
    normalized_source_url = (payload.source_url or "").strip() or None

    # 1. Idempotency check by source_url
    if normalized_source_url:
        existing = NewsArticle.objects.filter(source_url=normalized_source_url).first()
        if existing:
            return 200, NewsIngestOut(
                created=False,
                duplicate=True,
                id=existing.id,
                slug=existing.slug,
                status=existing.status,
                image_downloaded=bool(existing.featured_image),
                image_warning=None,
                message="La noticia ya existía (idempotencia por source_url).",
            )

    # 2. Optional category lookup
    category = None
    if payload.category_slug:
        category = Category.objects.filter(
            slug=payload.category_slug.strip(),
            kind=Category.Kind.NEWS,
        ).first()

    # 3. Fault-tolerant remote image download -> WebP
    webp_image = None
    image_warning = None
    if payload.featured_image_url and payload.featured_image_url.strip():
        webp_image, image_warning = download_and_convert_image(
            payload.featured_image_url.strip(),
            filename_hint=slugify(payload.title)[:60] or "news-cover",
        )

    # 4. Create article (race-safe fallback for concurrent duplicate source_url)
    article = NewsArticle(
        title=payload.title.strip()[:200],
        summary=payload.summary.strip()[:500],
        body=payload.body.strip(),
        source_name=payload.source_name.strip()[:120],
        source_url=normalized_source_url,
        original_published_at=payload.original_published_at,
        status=payload.status,
        is_featured=payload.is_featured,
        category=category,
    )
    if webp_image:
        article.featured_image = webp_image

    try:
        article.save()
    except IntegrityError:
        if normalized_source_url:
            existing = NewsArticle.objects.filter(source_url=normalized_source_url).first()
            if existing:
                return 200, NewsIngestOut(
                    created=False,
                    duplicate=True,
                    id=existing.id,
                    slug=existing.slug,
                    status=existing.status,
                    image_downloaded=bool(existing.featured_image),
                    image_warning=None,
                    message="La noticia ya existía (idempotencia por source_url).",
                )
        raise

    # 5. Attach tags
    if payload.tags:
        tag_objs = []
        for raw_tag in payload.tags:
            clean_name = raw_tag.strip()[:60]
            if not clean_name:
                continue
            tag_slug = slugify(clean_name)[:80]
            if not tag_slug:
                continue
            tag_obj, _ = Tag.objects.get_or_create(slug=tag_slug, defaults={"name": clean_name})
            tag_objs.append(tag_obj)
        if tag_objs:
            article.tags.set(tag_objs)

    # 6. Attach related members (match by slug or stage_name)
    if payload.related_members:
        cleaned_members = [m.strip() for m in payload.related_members if m.strip()]
        if cleaned_members:
            query = Q()
            for item in cleaned_members:
                query |= Q(slug__iexact=item) | Q(stage_name__iexact=item)
            members = list(Member.objects.filter(query))
            if members:
                article.related_members.set(members)

    return 201, NewsIngestOut(
        created=True,
        duplicate=False,
        id=article.id,
        slug=article.slug,
        status=article.status,
        image_downloaded=bool(article.featured_image),
        image_warning=image_warning,
        message=(
            "Noticia guardada correctamente."
            if not image_warning
            else "Noticia guardada sin imagen destacada (descarga fallida registrada en logs)."
        ),
    )
