from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import MediaItem


@admin.register(MediaItem)
class MediaItemAdmin(ModelAdmin):
    list_display = (
        "title",
        "show_media_type",
        "embed_provider",
        "year",
        "era",
        "uploaded_by",
        "created_at",
    )
    list_filter = ("media_type", "embed_provider", "year", "era", "members")
    search_fields = ("title", "caption", "embed_id", "external_url")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("members",)

    fieldsets = (
        (
            "Información General",
            {
                "fields": ("title", "slug", "media_type", "caption"),
            },
        ),
        (
            "Imagen Local o Externa",
            {
                "fields": ("image_file", "external_url"),
            },
        ),
        (
            "Video Embebido (Facade)",
            {
                "fields": ("embed_provider", "embed_id", "thumbnail"),
            },
        ),
        (
            "Clasificación y Metadatos",
            {
                "fields": ("year", "era", "members", "uploaded_by"),
            },
        ),
    )

    @display(
        description="Tipo",
        label={
            MediaItem.MediaType.IMAGE_UPLOAD: "success",
            MediaItem.MediaType.IMAGE_URL: "info",
            MediaItem.MediaType.VIDEO_EMBED: "warning",
        },
    )
    def show_media_type(self, obj):
        return obj.media_type, obj.get_media_type_display()

    def save_model(self, request, obj, form, change):
        if not obj.uploaded_by_id:
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)
