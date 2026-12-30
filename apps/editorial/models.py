import math
import re

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from apps.core.media_utils import convert_to_webp


def generate_unique_slug(model_cls, value: str, max_length: int = 200, instance_pk=None) -> str:
    """Generate a unique slug for a model instance."""
    base_slug = slugify(value)[: max_length - 10] or "publicacion"
    slug = base_slug
    counter = 2
    qs = model_cls.objects.all()
    if instance_pk:
        qs = qs.exclude(pk=instance_pk)
    while qs.filter(slug=slug).exists():
        slug = f"{base_slug}-{counter}"
        counter += 1
    return slug


def estimate_reading_time(markdown_text: str, words_per_minute: int = 200) -> int:
    """Estimate reading time in minutes from Markdown body."""
    if not markdown_text:
        return 1
    words = re.findall(r"\b\w+\b", markdown_text)
    return max(1, math.ceil(len(words) / words_per_minute))


class Category(models.Model):
    """Categorías separadas para Noticias y Blog."""

    class Kind(models.TextChoices):
        NEWS = "news", "Noticias"
        BLOG = "blog", "Blog"

    name = models.CharField("Nombre", max_length=80)
    slug = models.SlugField(max_length=100, unique=True)
    kind = models.CharField(
        "Sección",
        max_length=10,
        choices=Kind.choices,
        default=Kind.BLOG,
    )

    class Meta:
        ordering = ["kind", "name"]
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"

    def __str__(self) -> str:
        return f"{self.name} ({self.get_kind_display()})"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Category, self.name, max_length=100, instance_pk=self.pk)
        super().save(*args, **kwargs)


class Tag(models.Model):
    """Etiquetas compartidas entre Noticias y Blog."""

    name = models.CharField("Nombre", max_length=60)
    slug = models.SlugField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Etiqueta"
        verbose_name_plural = "Etiquetas"

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Tag, self.name, max_length=80, instance_pk=self.pk)
        super().save(*args, **kwargs)


class PublicationStatus(models.TextChoices):
    DRAFT = "draft", "Borrador"
    PUBLISHED = "published", "Publicado"


class NewsArticle(models.Model):
    """Noticias breves y actualizadas (captura manual en Admin o ingesta n8n)."""

    title = models.CharField("Título", max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    summary = models.TextField(
        "Resumen",
        max_length=500,
        blank=True,
        help_text="Extracto breve para tarjetas y el Hero del Home.",
    )
    body = models.TextField(
        "Contenido (Markdown)",
        help_text="Soporta formato Markdown (**negrita**, *cursiva*, ## subtítulos, listas, enlaces). Se sanitiza automáticamente.",
    )
    featured_image = models.ImageField(
        "Imagen destacada",
        upload_to="editorial/news/",
        blank=True,
        null=True,
        help_text="Recomendado: 1600×900 px (16:9). Se convierte automáticamente a WebP.",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="news_articles",
        limit_choices_to={"kind": Category.Kind.NEWS},
        verbose_name="Categoría",
    )
    source_name = models.CharField("Fuente (nombre)", max_length=120, blank=True)
    source_url = models.URLField(
        "URL de fuente original",
        max_length=500,
        unique=True,
        null=True,
        blank=True,
        help_text="Única para evitar duplicados en ingesta n8n. Déjala vacía si es redacción propia.",
    )
    status = models.CharField(
        "Estado",
        max_length=12,
        choices=PublicationStatus.choices,
        default=PublicationStatus.DRAFT,
        db_index=True,
    )
    is_featured = models.BooleanField(
        "Destacada en Hero",
        default=False,
        help_text="Marca esta noticia para mostrarla en el Hero principal del Home.",
    )
    published_at = models.DateTimeField("Fecha de publicación", null=True, blank=True, db_index=True)
    original_published_at = models.DateTimeField("Fecha original de la fuente", null=True, blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="news_articles",
        verbose_name="Autor",
    )
    tags = models.ManyToManyField(Tag, blank=True, related_name="news_articles", verbose_name="Etiquetas")
    related_members = models.ManyToManyField(
        "wiki.Member",
        blank=True,
        related_name="news_articles",
        verbose_name="Integrantes relacionadas",
    )
    created_at = models.DateTimeField("Creado el", auto_now_add=True)
    updated_at = models.DateTimeField("Actualizado el", auto_now=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]
        verbose_name = "Noticia"
        verbose_name_plural = "Noticias"

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("editorial:news_detail", kwargs={"slug": self.slug})

    @property
    def display_date(self):
        return self.published_at or self.created_at

    @property
    def excerpt_text(self) -> str:
        if self.summary.strip():
            return self.summary.strip()
        plain = re.sub(r"[#*`_>\[\]()]", "", self.body or "")
        return " ".join(plain.split())[:220]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(NewsArticle, self.title, max_length=220, instance_pk=self.pk)
        if self.source_url is not None and not self.source_url.strip():
            self.source_url = None
        if self.status == PublicationStatus.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        if self.featured_image and not str(self.featured_image.name).lower().endswith(".webp"):
            self.featured_image = convert_to_webp(self.featured_image, max_width=1600, max_height=900)
        super().save(*args, **kwargs)


class BlogPost(models.Model):
    """Artículos editoriales profundos: análisis, teorías, crónicas y rankings."""

    title = models.CharField("Título", max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    excerpt = models.TextField(
        "Extracto",
        max_length=500,
        blank=True,
        help_text="Resumen editorial visible en tarjetas y listados.",
    )
    body = models.TextField(
        "Contenido (Markdown)",
        help_text="Soporta formato Markdown (**negrita**, *cursiva*, ## subtítulos, citas, listas, enlaces). Se sanitiza automáticamente.",
    )
    cover_image = models.ImageField(
        "Imagen de portada",
        upload_to="editorial/blog/",
        blank=True,
        null=True,
        help_text="Recomendado: 1280×720 px (16:9). Se convierte automáticamente a WebP.",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="blog_posts",
        limit_choices_to={"kind": Category.Kind.BLOG},
        verbose_name="Categoría",
    )
    tags = models.ManyToManyField(Tag, blank=True, related_name="blog_posts", verbose_name="Etiquetas")
    related_members = models.ManyToManyField(
        "wiki.Member",
        blank=True,
        related_name="blog_posts",
        verbose_name="Integrantes relacionadas",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="blog_posts",
        verbose_name="Autor",
    )
    status = models.CharField(
        "Estado",
        max_length=12,
        choices=PublicationStatus.choices,
        default=PublicationStatus.DRAFT,
        db_index=True,
    )
    is_featured = models.BooleanField("Destacado", default=False)
    reading_time_minutes = models.PositiveSmallIntegerField(
        "Tiempo de lectura (min)",
        default=1,
        help_text="Se calcula automáticamente al guardar según la extensión del artículo.",
    )
    published_at = models.DateTimeField("Fecha de publicación", null=True, blank=True, db_index=True)
    created_at = models.DateTimeField("Creado el", auto_now_add=True)
    updated_at = models.DateTimeField("Actualizado el", auto_now=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]
        verbose_name = "Artículo del Blog"
        verbose_name_plural = "Artículos del Blog"

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("editorial:blog_detail", kwargs={"slug": self.slug})

    @property
    def display_date(self):
        return self.published_at or self.created_at

    @property
    def excerpt_text(self) -> str:
        if self.excerpt.strip():
            return self.excerpt.strip()
        plain = re.sub(r"[#*`_>\[\]()]", "", self.body or "")
        return " ".join(plain.split())[:220]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(BlogPost, self.title, max_length=220, instance_pk=self.pk)
        self.reading_time_minutes = estimate_reading_time(self.body)
        if self.status == PublicationStatus.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        if self.cover_image and not str(self.cover_image.name).lower().endswith(".webp"):
            self.cover_image = convert_to_webp(self.cover_image, max_width=1280, max_height=720)
        super().save(*args, **kwargs)
