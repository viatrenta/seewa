from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse

from apps.core.search import run_global_search
from apps.editorial.models import BlogPost, NewsArticle, PublicationStatus
from apps.engagement.models import Poll
from apps.engagement.views import build_poll_state
from apps.media_hub.models import MediaItem
from apps.wiki.models import Member


def home_view(request):
    members = Member.objects.all()

    published_news_qs = (
        NewsArticle.objects.filter(status=PublicationStatus.PUBLISHED)
        .select_related("category", "author")
        .prefetch_related("related_members")
    )

    hero_article = published_news_qs.filter(is_featured=True).first() or published_news_qs.first()

    recent_news = list(
        published_news_qs.exclude(pk=hero_article.pk)[:4]
        if hero_article
        else published_news_qs[:4]
    )
    recent_blog = list(
        BlogPost.objects.filter(status=PublicationStatus.PUBLISHED)
        .select_related("category", "author")
        .prefetch_related("related_members")[:4]
    )

    highlights = []
    for item in recent_news:
        highlights.append(
            {
                "kind": "news",
                "kind_label": item.category.name if item.category else "Noticias",
                "title": item.title,
                "excerpt": item.excerpt_text,
                "image": item.featured_image,
                "url": item.get_absolute_url(),
                "date": item.display_date,
                "meta": item.source_name or "Redacción BLINK",
            }
        )
    for item in recent_blog:
        highlights.append(
            {
                "kind": "blog",
                "kind_label": item.category.name if item.category else "Blog",
                "title": item.title,
                "excerpt": item.excerpt_text,
                "image": item.cover_image,
                "url": item.get_absolute_url(),
                "date": item.display_date,
                "meta": f"{item.reading_time_minutes} min de lectura",
            }
        )

    highlights.sort(key=lambda x: x["date"], reverse=True)
    community_highlights = highlights[:4]

    gallery_preview = list(
        MediaItem.objects.select_related("era").prefetch_related("members")[:4]
    )

    featured_poll = (
        Poll.objects.filter(is_active=True, is_featured_home=True).first()
        or Poll.objects.filter(is_active=True).first()
    )
    featured_poll_state = build_poll_state(featured_poll, request.user) if featured_poll else None

    return render(
        request,
        "core/home.html",
        {
            "members": members,
            "hero_article": hero_article,
            "community_highlights": community_highlights,
            "gallery_preview": gallery_preview,
            "featured_poll_state": featured_poll_state,
        },
    )


def search_view(request):
    query = request.GET.get("q", "").strip()
    results = run_global_search(query)
    return render(
        request,
        "core/search.html",
        {
            "query": query,
            **results,
        },
    )


def privacy_view(request):
    return render(request, "core/privacy.html")


def terms_view(request):
    return render(request, "core/terms.html")


def robots_txt_view(request):
    admin_prefix = f"/{settings.DJANGO_ADMIN_URL.strip('/')}/"
    sitemap_url = request.build_absolute_uri(reverse("sitemap"))
    lines = [
        "User-agent: *",
        f"Disallow: {admin_prefix}",
        "Disallow: /api/",
        "Disallow: /cuentas/",
        "Disallow: /cuenta/",
        "Disallow: /buscar/",
        "",
        f"Sitemap: {sitemap_url}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


def coming_soon_view(request, section_title, section_description, phase_label):
    return render(
        request,
        "core/coming_soon.html",
        {
            "section_title": section_title,
            "section_description": section_description,
            "phase_label": phase_label,
        },
    )
