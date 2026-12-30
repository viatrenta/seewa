import re
from urllib.parse import urlparse

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.media_utils import convert_to_webp
from apps.wiki.models import extract_youtube_id


def _generate_unique_media_slug(title: str, instance_pk=None) -> str:
    base = slugify(title)[:165] or "media"
    slug = base
    counter = 2
    qs = MediaItem.objects.all()
    if instance_pk:
        qs = qs.exclude(pk=instance_pk)
    while qs.filter(slug=slug).exists():
        slug = f"{base}-{counter}"
        counter += 1
    return slug


def extract_embed_id(provider: str, raw_value: str) -> str:
    """Normalize a full video URL or bare ID into a safe provider video ID."""
    raw = (raw_value or "").strip()
    if not raw:
        return ""

    if provider == "youtube":
        return extract_youtube_id(raw)

    if provider == "vimeo":
        if raw.isdigit():
            return raw
        match = re.search(r"vimeo\.com/(?:video/|channels/[^/]+/)?(\d+)", raw)
        return match.group(1) if match else raw

    if provider == "tiktok":
        if raw.isdigit():
            return raw
        match = re.search(r"tiktok\.com/.*/video/(\d+)", raw)
        return match.group(1) if match else raw

    return raw


class MediaItem(models.Model):
    """Galería híbrida: fotos locales en WebP, URLs externas y videos embebidos con patrón facade."""

    class MediaType(models.TextChoices):
        IMAGE_UPLOAD = "image_upload", "Imagen subida (WebP)"
        IMAGE_URL = "image_url", "Imagen externa (URL)"
        VIDEO_EMBED = "video_embed", "Video embebido (Facade)"

    class EmbedProvider(models.TextChoices):
        YOUTUBE = "youtube", "YouTube"
        TIKTOK = "tiktok", "TikTok"
        VIMEO = "vimeo", "Vimeo"

    title = models.CharField("Título", max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    media_type = models.CharField(
        "Tipo de medio",
        max_length=20,
        choices=MediaType.choices,
        default=MediaType.IMAGE_UPLOAD,
        db_index=True,
    )
    image_file = models.ImageField(
        "Archivo de imagen",
        upload_to="media_hub/images/",
        blank=True,
        null=True,
        help_text="Se convierte automáticamente a WebP (calidad 82%).",
    )
    external_url = models.URLField(
        "URL externa (imagen o enlace del video)",
        max_length=500,
        blank=True,
        help_text="Para imágenes externas o como enlace original de YouTube/TikTok/Vimeo.",
    )
    embed_provider = models.CharField(
        "Plataforma de video",
        max_length=15,
        choices=EmbedProvider.choices,
        blank=True,
    )
    embed_id = models.CharField(
        "ID del video",
        max_length=120,
        blank=True,
        help_text="Se extrae automáticamente si pegas una URL de YouTube, Vimeo o TikTok.",
    )
    thumbnail = models.ImageField(
        "Miniatura (Facade para videos)",
        upload_to="media_hub/thumbnails/",
        blank=True,
        null=True,
        help_text="Opcional para YouTube (se obtiene automáticamente). Recomendado 1280×720.",
    )
    caption = models.TextField("Descripción / Leyenda", max_length=600, blank=True)
    year = models.PositiveSmallIntegerField("Año", null=True, blank=True, db_index=True)
    era = models.ForeignKey(
        "wiki.Era",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="media_items",
        verbose_name="Era",
    )
    members = models.ManyToManyField(
        "wiki.Member",
        blank=True,
        related_name="media_items",
        verbose_name="Integrantes",
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_media",
        verbose_name="Subido por",
    )
    created_at = models.DateTimeField("Creado el", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Elemento de Galería"
        verbose_name_plural = "Elementos de Galería"

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("media_hub:media_detail", kwargs={"slug": self.slug})

    @property
    def is_video(self) -> bool:
        return self.media_type == self.MediaType.VIDEO_EMBED

    @property
    def display_image_url(self) -> str:
        """Best image/thumbnail URL for grids and video facades."""
        if self.media_type == self.MediaType.IMAGE_UPLOAD and self.image_file:
            return self.image_file.url
        if self.media_type == self.MediaType.IMAGE_URL and self.external_url:
            return self.external_url
        if self.thumbnail:
            return self.thumbnail.url
        if self.is_video and self.embed_provider == self.EmbedProvider.YOUTUBE and self.embed_id:
            return f"https://i.ytimg.com/vi/{self.embed_id}/hqdefault.jpg"
        return ""

    @property
    def embed_iframe_url(self) -> str:
        """Safe privacy-friendly embed URL loaded ONLY on click (facade pattern)."""
        if not self.is_video or not self.embed_id:
            return ""
        if self.embed_provider == self.EmbedProvider.YOUTUBE:
            return f"https://www.youtube-nocookie.com/embed/{self.embed_id}?autoplay=1&rel=0"
        if self.embed_provider == self.EmbedProvider.VIMEO:
            return f"https://player.vimeo.com/video/{self.embed_id}?autoplay=1"
        if self.embed_provider == self.EmbedProvider.TIKTOK:
            return f"https://www.tiktok.com/embed/v2/{self.embed_id}"
        return ""

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _generate_unique_media_slug(self.title, instance_pk=self.pk)

        if self.is_video:
            raw_source = self.embed_id or self.external_url
            if not self.embed_provider and raw_source:
                host = (urlparse(raw_source).hostname or "").lower()
                if "youtu" in host:
                    self.embed_provider = self.EmbedProvider.YOUTUBE
                elif "vimeo" in host:
                    self.embed_provider = self.EmbedProvider.VIMEO
                elif "tiktok" in host:
                    self.embed_provider = self.EmbedProvider.TIKTOK
            if self.embed_provider and raw_source:
                self.embed_id = extract_embed_id(self.embed_provider, raw_source)

        if self.image_file and not str(self.image_file.name).lower().endswith(".webp"):
            self.image_file = convert_to_webp(self.image_file, max_width=1600, max_height=1600)
        if self.thumbnail and not str(self.thumbnail.name).lower().endswith(".webp"):
            self.thumbnail = convert_to_webp(self.thumbnail, max_width=1280, max_height=720)

        super().save(*args, **kwargs)
