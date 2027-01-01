from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify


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


def _generate_unique_schedule_slug(title: str, event_date, instance_pk=None) -> str:
    date_part = event_date.strftime("%Y-%m-%d") if event_date else ""
    base = slugify(f"{title}-{date_part}" if date_part else title)[:185] or "actividad"
    slug = base
    counter = 2
    qs = ScheduleEvent.objects.all()
    if instance_pk:
        qs = qs.exclude(pk=instance_pk)
    while qs.filter(slug=slug).exists():
        slug = f"{base}-{counter}"
        counter += 1
    return slug


class ScheduleEvent(models.Model):
    """Calendario / Agenda de actividades de BLACKPINK (confirmadas y rumores)."""

    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Confirmado"
        RUMOR = "rumor", "Rumor"
        CANCELLED = "cancelled", "Cancelado / Pospuesto"

    class Category(models.TextChoices):
        CONCERT = "concert", "Concierto / Tour"
        RELEASE = "release", "Lanzamiento / Comeback"
        TV_SHOW = "tv_show", "Programa / Entrevista"
        AWARD_SHOW = "award_show", "Entrega de Premios"
        FAN_EVENT = "fan_event", "Evento / Fansign"
        ANNIVERSARY = "anniversary", "Cumpleaños / Aniversario"
        OTHER = "other", "Otro"

    title = models.CharField("Título de la actividad", max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    event_date = models.DateField("Fecha de inicio", db_index=True)
    end_date = models.DateField(
        "Fecha de fin (opcional)",
        null=True,
        blank=True,
        help_text="Opcional para conciertos de varios días, pop-ups o festivales.",
    )
    event_time = models.TimeField("Hora (opcional)", null=True, blank=True)
    timezone_label = models.CharField(
        "Zona horaria",
        max_length=20,
        blank=True,
        default="KST",
        help_text="Ej. KST, UTC, CDMX, Hora local.",
    )
    status = models.CharField(
        "Estado",
        max_length=12,
        choices=Status.choices,
        default=Status.CONFIRMED,
        db_index=True,
    )
    category = models.CharField(
        "Categoría",
        max_length=20,
        choices=Category.choices,
        default=Category.CONCERT,
        db_index=True,
    )
    members = models.ManyToManyField(
        "wiki.Member",
        blank=True,
        related_name="schedule_events",
        verbose_name="Integrantes",
        help_text="Déjalo vacío o selecciona las 4 si es actividad grupal (OT4).",
    )
    location = models.CharField(
        "Lugar / Plataforma",
        max_length=180,
        blank=True,
        help_text="Ej. Gocheok Sky Dome (Seúl), Mnet, YouTube, Coachella...",
    )
    description = models.TextField("Descripción / Detalles", max_length=1000, blank=True)
    source_url = models.URLField(
        "Enlace oficial / Fuente / Boletos",
        max_length=500,
        blank=True,
    )
    live_event = models.ForeignKey(
        LiveEvent,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="schedule_entries",
        verbose_name="Evento en Vivo relacionado",
        help_text="Opcional: vincula esta fecha con un hilo de Evento en Vivo del sitio.",
    )
    is_published = models.BooleanField("Visible en el calendario", default=True, db_index=True)
    created_at = models.DateTimeField("Creado el", auto_now_add=True)
    updated_at = models.DateTimeField("Actualizado el", auto_now=True)

    class Meta:
        ordering = ["event_date", "event_time", "title"]
        indexes = [
            models.Index(fields=["is_published", "event_date", "status"]),
        ]
        verbose_name = "Actividad de Calendario"
        verbose_name_plural = "Calendario de Actividades"

    def __str__(self) -> str:
        return f"{self.event_date:%Y-%m-%d} · {self.title} ({self.get_status_display()})"

    def get_absolute_url(self) -> str:
        base = reverse("schedule_calendar")
        return (
            f"{base}?year={self.event_date.year}&month={self.event_date.month}"
            f"&day={self.event_date.day}#actividad-{self.slug}"
        )

    @property
    def is_confirmed(self) -> bool:
        return self.status == self.Status.CONFIRMED

    @property
    def is_rumor(self) -> bool:
        return self.status == self.Status.RUMOR

    @property
    def is_cancelled(self) -> bool:
        return self.status == self.Status.CANCELLED

    @property
    def status_badge_classes(self) -> str:
        if self.status == self.Status.CONFIRMED:
            return "border-[#FF007F]/40 bg-[#FF007F]/15 text-[#F9A8D4]"
        if self.status == self.Status.RUMOR:
            return "border-dashed border-amber-400/50 bg-amber-500/10 text-amber-300"
        return "border-[#262632] bg-[#18181F] text-[#71717A] line-through"

    @property
    def status_dot_class(self) -> str:
        if self.status == self.Status.CONFIRMED:
            return "bg-[#FF007F] shadow-[0_0_8px_rgba(255,0,127,0.7)]"
        if self.status == self.Status.RUMOR:
            return "bg-amber-400"
        return "bg-[#71717A]"

    @property
    def time_display(self) -> str:
        if not self.event_time:
            return "Todo el día"
        tz = f" {self.timezone_label.strip()}" if self.timezone_label.strip() else ""
        return f"{self.event_time:%H:%M}{tz}"

    def save(self, *args, **kwargs):
        if self.end_date and self.end_date < self.event_date:
            self.end_date = self.event_date
        if not self.slug:
            self.slug = _generate_unique_schedule_slug(
                self.title,
                self.event_date,
                instance_pk=self.pk,
            )
        super().save(*args, **kwargs)
