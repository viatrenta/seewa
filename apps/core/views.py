from django.shortcuts import render

from apps.core.search import run_global_search
from apps.editorial.models import BlogPost, NewsArticle, PublicationStatus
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

    return render(
        request,
        "core/home.html",
        {
            "members": members,
            "hero_article": hero_article,
            "community_highlights": community_highlights,
            "gallery_preview": gallery_preview,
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
