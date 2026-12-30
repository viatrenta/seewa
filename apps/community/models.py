from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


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
