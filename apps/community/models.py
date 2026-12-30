from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Comment(models.Model):
    """Comentarios con HTMX reutilizables en Noticias, Blog, Galería y Eventos en Vivo."""

    class Status(models.TextChoices):
        PUBLISHED = "published", "Publicado"
        FLAGGED = "flagged", "Reportado (En revisión)"
        HIDDEN = "hidden", "Oculto"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comments",
        verbose_name="Usuario",
    )
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        verbose_name="Tipo de contenido",
    )
    object_id = models.PositiveBigIntegerField("ID del objeto")
    content_object = GenericForeignKey("content_type", "object_id")
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="replies",
        verbose_name="Respuesta a",
    )
    body = models.TextField("Comentario", max_length=1500)
    status = models.CharField(
        "Estado",
        max_length=12,
        choices=Status.choices,
        default=Status.PUBLISHED,
        db_index=True,
    )
    created_at = models.DateTimeField("Creado el", auto_now_add=True)
    updated_at = models.DateTimeField("Actualizado el", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["content_type", "object_id", "status", "created_at"]),
        ]
        verbose_name = "Comentario"
        verbose_name_plural = "Comentarios"

    def __str__(self) -> str:
        snippet = (self.body[:50] + "...") if len(self.body) > 50 else self.body
        return f"{self.user.public_name}: {snippet}"


class CommentReport(models.Model):
    """Reportes de comentarios enviados por la comunidad para la cola de moderación."""

    class Reason(models.TextChoices):
        SPAM = "spam", "Spam o publicidad"
        HARASSMENT = "harassment", "Acoso o falta de respeto"
        HATE_SPEECH = "hate_speech", "Discurso de odio"
        OFF_TOPIC = "off_topic", "Contenido inapropiado o fuera de tema"
        OTHER = "other", "Otro motivo"

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        REVIEWED = "reviewed", "Revisado (Acción tomada)"
        DISMISSED = "dismissed", "Desestimado"

    comment = models.ForeignKey(
        Comment,
        on_delete=models.CASCADE,
        related_name="reports",
        verbose_name="Comentario",
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comment_reports",
        verbose_name="Reportado por",
    )
    reason = models.CharField(
        "Motivo",
        max_length=20,
        choices=Reason.choices,
        default=Reason.OTHER,
    )
    details = models.TextField("Detalles adicionales", max_length=500, blank=True)
    status = models.CharField(
        "Estado",
        max_length=12,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    created_at = models.DateTimeField("Reportado el", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["comment", "reporter"],
                name="unique_comment_report_per_user",
            ),
        ]
        verbose_name = "Reporte de comentario"
        verbose_name_plural = "Reportes de comentarios"

    def __str__(self) -> str:
        return f"Reporte #{self.pk} sobre comentario #{self.comment_id}"


class LiveEvent(models.Model):
    """Modo Evento en Vivo: banner condicional de cuenta regresiva e hilo con HTMX polling."""

    class EventType(models.TextChoices):
        PREMIERE = "premiere", "Estreno / Comeback"
        CONCERT = "concert", "Concierto / Tour"
        ANNIVERSARY = "anniversary", "Aniversario"
        LIVESTREAM = "livestream", "Transmisión en Vivo"
        OTHER = "other", "Evento Especial"

    title = models.CharField("Título del evento", max_length=160)
    slug = models.SlugField(max_length=180, unique=True)
    description = models.TextField("Descripción", blank=True)
    event_type = models.CharField(
        "Tipo de evento",
        max_length=20,
        choices=EventType.choices,
        default=EventType.PREMIERE,
    )
    starts_at = models.DateTimeField("Fecha y hora de inicio")
    ends_at = models.DateTimeField("Fecha y hora de fin", null=True, blank=True)
    is_active = models.BooleanField(
        "Activo (mostrar banner en Home)",
        default=False,
        db_index=True,
        help_text="El banner de cuenta regresiva solo aparece si hay un evento activo.",
    )
    banner_cta_text = models.CharField(
        "Texto del botón en el banner",
        max_length=60,
        default="Unirme al hilo en vivo",
    )
    stream_or_info_url = models.URLField(
        "Enlace de transmisión o información oficial",
        max_length=500,
        blank=True,
    )
    created_at = models.DateTimeField("Creado el", auto_now_add=True)

    class Meta:
        ordering = ["-is_active", "-starts_at"]
        verbose_name = "Evento en Vivo"
        verbose_name_plural = "Eventos en Vivo"

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("community:live_event_detail", kwargs={"slug": self.slug})

    @property
    def is_live_now(self) -> bool:
        now = timezone.now()
        if self.ends_at:
            return self.starts_at <= now <= self.ends_at
        return self.starts_at <= now

    @property
    def has_ended(self) -> bool:
        return bool(self.ends_at and timezone.now() > self.ends_at)
