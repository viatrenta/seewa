"""Global search service using PostgreSQL Full-Text Search with SQLite dev fallback."""

from django.db import connection
from django.db.models import Q

from apps.community.models import ScheduleEvent
from apps.editorial.models import BlogPost, NewsArticle, PublicationStatus
from apps.media_hub.models import MediaItem
from apps.wiki.models import Album, Era, Member, Song


def _is_postgres() -> bool:
    return connection.vendor == "postgresql"


def _postgres_fts(queryset, weighted_fields: list[tuple[str, str]], query: str, fallback_q: Q, limit: int = 12):
    from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector

    vector = None
    for field_name, weight in weighted_fields:
        sv = SearchVector(field_name, weight=weight, config="spanish")
        vector = sv if vector is None else vector + sv

    search_query = SearchQuery(query, config="spanish", search_type="websearch")
    fts_results = list(
        queryset.annotate(search_rank=SearchRank(vector, search_query))
        .filter(search_rank__gt=0.01)
        .order_by("-search_rank")[:limit]
    )
    if fts_results:
        return fts_results
    # Fallback to icontains for partial/substring matches (e.g., short prefixes or K-pop names)
    return list(queryset.filter(fallback_q)[:limit])


def run_global_search(query: str) -> dict:
    """Search across News, Blog, Wiki (Members, Eras, Albums, Songs), and Gallery."""
    clean_query = (query or "").strip()
    if not clean_query:
        return {
            "news_results": [],
            "blog_results": [],
            "members": [],
            "eras": [],
            "albums": [],
            "songs": [],
            "media_results": [],
            "schedule_results": [],
            "total_results": 0,
            "using_postgres_fts": _is_postgres(),
        }

    use_pg = _is_postgres()

    # 1. News
    news_base = NewsArticle.objects.filter(status=PublicationStatus.PUBLISHED).select_related("category")
    news_q = (
        Q(title__icontains=clean_query)
        | Q(summary__icontains=clean_query)
        | Q(body__icontains=clean_query)
        | Q(source_name__icontains=clean_query)
    )
    news_results = (
        _postgres_fts(
            news_base,
            [("title", "A"), ("summary", "B"), ("body", "C"), ("source_name", "C")],
            clean_query,
            news_q,
            limit=10,
        )
        if use_pg
        else list(news_base.filter(news_q)[:10])
    )

    # 2. Blog
    blog_base = BlogPost.objects.filter(status=PublicationStatus.PUBLISHED).select_related("category", "author")
    blog_q = (
        Q(title__icontains=clean_query)
        | Q(excerpt__icontains=clean_query)
        | Q(body__icontains=clean_query)
    )
    blog_results = (
        _postgres_fts(
            blog_base,
            [("title", "A"), ("excerpt", "B"), ("body", "C")],
            clean_query,
            blog_q,
            limit=10,
        )
        if use_pg
        else list(blog_base.filter(blog_q)[:10])
    )

    # 3. Wiki: Members
    member_base = Member.objects.all()
    member_q = (
        Q(stage_name__icontains=clean_query)
        | Q(full_name__icontains=clean_query)
        | Q(role__icontains=clean_query)
        | Q(bio__icontains=clean_query)
    )
    members = (
        _postgres_fts(
            member_base,
            [("stage_name", "A"), ("full_name", "A"), ("role", "B"), ("bio", "C")],
            clean_query,
            member_q,
            limit=8,
        )
        if use_pg
        else list(member_base.filter(member_q)[:8])
    )

    # 4. Wiki: Eras
    era_base = Era.objects.all()
    era_q = Q(name__icontains=clean_query) | Q(description__icontains=clean_query)
    eras = (
        _postgres_fts(
            era_base,
            [("name", "A"), ("description", "B")],
            clean_query,
            era_q,
            limit=8,
        )
        if use_pg
        else list(era_base.filter(era_q)[:8])
    )

    # 5. Wiki: Albums
    album_base = Album.objects.select_related("era")
    album_q = Q(title__icontains=clean_query) | Q(description__icontains=clean_query)
    albums = (
        _postgres_fts(
            album_base,
            [("title", "A"), ("description", "B")],
            clean_query,
            album_q,
            limit=10,
        )
        if use_pg
        else list(album_base.filter(album_q)[:10])
    )

    # 6. Wiki: Songs
    song_base = Song.objects.select_related("album", "album__era")
    song_q = (
        Q(title__icontains=clean_query)
        | Q(lyrics__icontains=clean_query)
        | Q(credits__icontains=clean_query)
        | Q(trivia__icontains=clean_query)
        | Q(album__title__icontains=clean_query)
    )
    songs = (
        _postgres_fts(
            song_base,
            [("title", "A"), ("trivia", "B"), ("credits", "B"), ("lyrics", "C")],
            clean_query,
            song_q,
            limit=12,
        )
        if use_pg
        else list(song_base.filter(song_q)[:12])
    )

    # 7. Gallery: MediaItem
    media_base = MediaItem.objects.select_related("era").prefetch_related("members")
    media_q = Q(title__icontains=clean_query) | Q(caption__icontains=clean_query)
    media_results = (
        _postgres_fts(
            media_base,
            [("title", "A"), ("caption", "B")],
            clean_query,
            media_q,
            limit=12,
        )
        if use_pg
        else list(media_base.filter(media_q)[:12])
    )

    # 8. Schedule Calendar: ScheduleEvent
    schedule_base = (
        ScheduleEvent.objects.filter(is_published=True)
        .select_related("live_event")
        .prefetch_related("members")
    )
    schedule_q = (
        Q(title__icontains=clean_query)
        | Q(location__icontains=clean_query)
        | Q(description__icontains=clean_query)
    )
    schedule_results = (
        _postgres_fts(
            schedule_base,
            [("title", "A"), ("location", "B"), ("description", "C")],
            clean_query,
            schedule_q,
            limit=12,
        )
        if use_pg
        else list(schedule_base.filter(schedule_q)[:12])
    )

    total = (
        len(news_results)
        + len(blog_results)
        + len(members)
        + len(eras)
        + len(albums)
        + len(songs)
        + len(media_results)
        + len(schedule_results)
    )

    return {
        "news_results": news_results,
        "blog_results": blog_results,
        "members": members,
        "eras": eras,
        "albums": albums,
        "songs": songs,
        "media_results": media_results,
        "schedule_results": schedule_results,
        "total_results": total,
        "using_postgres_fts": use_pg,
    }
