from django.db.models import Count
from django.shortcuts import get_object_or_404, render

from .models import Album, Era, Member, Song


def wiki_home(request):
    members = Member.objects.all()
    eras = Era.objects.annotate(albums_count=Count("albums"))
    featured_albums = Album.objects.select_related("era").annotate(songs_count=Count("songs"))[:6]
    return render(
        request,
        "wiki/wiki_home.html",
        {
            "members": members,
            "eras": eras,
            "featured_albums": featured_albums,
        },
    )


def era_detail(request, slug):
    era = get_object_or_404(Era, slug=slug)
    albums = era.albums.annotate(songs_count=Count("songs")).order_by("release_date")
    other_eras = Era.objects.exclude(pk=era.pk)
    return render(
        request,
        "wiki/era_detail.html",
        {
            "era": era,
            "albums": albums,
            "other_eras": other_eras,
        },
    )


def member_detail(request, slug):
    member = get_object_or_404(Member, slug=slug)
    other_members = Member.objects.exclude(pk=member.pk)
    raw_songs = list(member.songs.select_related("album", "album__era")[:16])
    # Show songs with an official MV first so the default inline player has video ready
    raw_songs.sort(key=lambda s: (0 if s.youtube_embed_id else 1, s.album.release_date or s.id))

    member_songs_payload = [
        {
            "id": s.id,
            "title": s.title,
            "album": s.album.title,
            "duration": s.duration_display,
            "credits": s.credits,
            "trivia": s.trivia,
            "youtube_id": s.youtube_embed_id,
            "thumbnail": s.youtube_thumbnail_url,
            "youtube_url": s.youtube_url,
            "detail_url": s.get_absolute_url(),
        }
        for s in raw_songs
    ]

    return render(
        request,
        "wiki/member_detail.html",
        {
            "member": member,
            "other_members": other_members,
            "member_songs": raw_songs,
            "member_songs_payload": member_songs_payload,
        },
    )


def discography_list(request):
    album_type = request.GET.get("tipo", "").strip()
    era_slug = request.GET.get("era", "").strip()

    queryset = Album.objects.select_related("era").annotate(songs_count=Count("songs"))

    active_era = None
    if album_type in dict(Album.AlbumType.choices):
        queryset = queryset.filter(album_type=album_type)
    else:
        album_type = ""

    if era_slug:
        active_era = Era.objects.filter(slug=era_slug).first()
        if active_era:
            queryset = queryset.filter(era=active_era)

    return render(
        request,
        "wiki/discography.html",
        {
            "albums": queryset,
            "eras": Era.objects.all(),
            "album_types": Album.AlbumType.choices,
            "active_type": album_type,
            "active_era": active_era,
        },
    )


def album_detail(request, slug):
    album = get_object_or_404(
        Album.objects.select_related("era").prefetch_related("songs__members"),
        slug=slug,
    )
    songs = album.songs.all()
    other_albums = Album.objects.exclude(pk=album.pk).select_related("era")[:3]
    return render(
        request,
        "wiki/album_detail.html",
        {
            "album": album,
            "songs": songs,
            "other_albums": other_albums,
        },
    )


def song_detail(request, slug):
    song = get_object_or_404(
        Song.objects.select_related("album", "album__era").prefetch_related("members"),
        slug=slug,
    )
    album_songs = song.album.songs.all()
    return render(
        request,
        "wiki/song_detail.html",
        {
            "song": song,
            "album_songs": album_songs,
        },
    )
