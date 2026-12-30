from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline

from .models import Album, Era, Member, Song


@admin.register(Era)
class EraAdmin(ModelAdmin):
    list_display = ("name", "year_start", "year_end", "accent_color", "order")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "description")


@admin.register(Member)
class MemberAdmin(ModelAdmin):
    list_display = ("stage_name", "full_name", "role", "accent_color", "order")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("stage_name",)}
    search_fields = ("stage_name", "full_name", "role")


class SongInline(TabularInline):
    model = Song
    extra = 1
    fields = ("track_number", "title", "slug", "duration_seconds", "youtube_url")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Album)
class AlbumAdmin(ModelAdmin):
    list_display = ("title", "album_type", "era", "release_date", "songs_count")
    list_filter = ("album_type", "era", "release_date")
    search_fields = ("title", "description")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [SongInline]

    @admin.display(description="Canciones")
    def songs_count(self, obj):
        return obj.songs.count()


@admin.register(Song)
class SongAdmin(ModelAdmin):
    list_display = ("title", "album", "track_number", "duration_display", "has_mv")
    list_filter = ("album", "album__era", "members")
    search_fields = ("title", "lyrics", "credits", "trivia", "album__title")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("members",)

    @admin.display(description="Duración")
    def duration_display(self, obj):
        return obj.duration_display

    @admin.display(description="MV", boolean=True)
    def has_mv(self, obj):
        return bool(obj.youtube_url)
