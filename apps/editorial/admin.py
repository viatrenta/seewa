from django import forms
from django.contrib import admin
from django.db import models
from django.utils import timezone
from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import BlogPost, Category, NewsArticle, PublicationStatus, Tag


@admin.register(Category)
class CategoryAdmin(ModelAdmin):
    list_display = ("name", "kind", "slug")
    list_filter = ("kind",)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Tag)
class TagAdmin(ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


class MarkdownEditorMixin:
    formfield_overrides = {
        models.TextField: {
            "widget": forms.Textarea(
                attrs={
                    "rows": 14,
                    "class": "font-mono text-sm",
                }
            )
        },
    }


@admin.register(NewsArticle)
class NewsArticleAdmin(MarkdownEditorMixin, ModelAdmin):
    list_display = (
        "title",
        "show_status",
        "is_featured",
        "category",
        "source_name",
        "published_at",
        "created_at",
    )
    list_filter = ("status", "is_featured", "category", "related_members", "published_at")
    search_fields = ("title", "summary", "body", "source_name", "source_url")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("tags", "related_members")
    date_hierarchy = "published_at"
    actions = ("publish_selected", "mark_as_draft")

    fieldsets = (
        (
            "Contenido de la Noticia",
            {
                "fields": ("title", "slug", "summary", "body"),
            },
        ),
        (
            "Imagen y Fuente",
            {
                "fields": ("featured_image", "source_name", "source_url", "original_published_at"),
            },
        ),
        (
            "Clasificación",
            {
                "fields": ("category", "tags", "related_members"),
            },
        ),
        (
            "Publicación",
            {
                "fields": ("status", "is_featured", "published_at", "author"),
            },
        ),
    )

    @display(
        description="Estado",
        label={
            PublicationStatus.PUBLISHED: "success",
            PublicationStatus.DRAFT: "warning",
        },
    )
    def show_status(self, obj):
        return obj.status, obj.get_status_display()

    @admin.action(description="Publicar noticias seleccionadas")
    def publish_selected(self, request, queryset):
        now = timezone.now()
        updated = 0
        for article in queryset:
            article.status = PublicationStatus.PUBLISHED
            if not article.published_at:
                article.published_at = now
            article.save(update_fields=["status", "published_at", "updated_at"])
            updated += 1
        self.message_user(request, f"{updated} noticia(s) publicada(s).")

    @admin.action(description="Pasar seleccionadas a borrador")
    def mark_as_draft(self, request, queryset):
        count = queryset.update(status=PublicationStatus.DRAFT)
        self.message_user(request, f"{count} noticia(s) movida(s) a borrador.")

    def save_model(self, request, obj, form, change):
        if not obj.author_id:
            obj.author = request.user
        super().save_model(request, obj, form, change)


@admin.register(BlogPost)
class BlogPostAdmin(MarkdownEditorMixin, ModelAdmin):
    list_display = (
        "title",
        "show_status",
        "is_featured",
        "category",
        "author",
        "reading_time_minutes",
        "published_at",
    )
    list_filter = ("status", "is_featured", "category", "related_members", "published_at")
    search_fields = ("title", "excerpt", "body")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("tags", "related_members")
    readonly_fields = ("reading_time_minutes",)
    date_hierarchy = "published_at"
    actions = ("publish_selected", "mark_as_draft")

    fieldsets = (
        (
            "Artículo Editorial",
            {
                "fields": ("title", "slug", "excerpt", "body"),
            },
        ),
        (
            "Portada y Clasificación",
            {
                "fields": ("cover_image", "category", "tags", "related_members"),
            },
        ),
        (
            "Publicación",
            {
                "fields": ("status", "is_featured", "published_at", "author", "reading_time_minutes"),
            },
        ),
    )

    @display(
        description="Estado",
        label={
            PublicationStatus.PUBLISHED: "success",
            PublicationStatus.DRAFT: "warning",
        },
    )
    def show_status(self, obj):
        return obj.status, obj.get_status_display()

    @admin.action(description="Publicar artículos seleccionados")
    def publish_selected(self, request, queryset):
        now = timezone.now()
        updated = 0
        for post in queryset:
            post.status = PublicationStatus.PUBLISHED
            if not post.published_at:
                post.published_at = now
            post.save(update_fields=["status", "published_at", "updated_at"])
            updated += 1
        self.message_user(request, f"{updated} artículo(s) publicado(s).")

    @admin.action(description="Pasar seleccionados a borrador")
    def mark_as_draft(self, request, queryset):
        count = queryset.update(status=PublicationStatus.DRAFT)
        self.message_user(request, f"{count} artículo(s) movido(s) a borrador.")

    def save_model(self, request, obj, form, change):
        if not obj.author_id:
            obj.author = request.user
        super().save_model(request, obj, form, change)
