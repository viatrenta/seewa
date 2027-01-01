from django.contrib import admin
from django.db.models import Count
from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import Comment, CommentReport, LiveEvent, ScheduleEvent


@admin.register(Comment)
class CommentAdmin(ModelAdmin):
    list_display = (
        "id",
        "user",
        "short_body",
        "content_type",
        "show_status",
        "reports_count",
        "created_at",
    )
    list_filter = ("status", "content_type", "created_at")
    search_fields = ("body", "user__username", "user__display_name", "user__email")
    readonly_fields = ("user", "content_type", "object_id", "parent", "created_at", "updated_at")
    actions = ("approve_comments", "hide_comments", "flag_comments")

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("user", "content_type")
            .annotate(_reports_count=Count("reports"))
        )

    @admin.display(description="Extracto")
    def short_body(self, obj):
        return (obj.body[:75] + "...") if len(obj.body) > 75 else obj.body

    @admin.display(description="Reportes", ordering="_reports_count")
    def reports_count(self, obj):
        return getattr(obj, "_reports_count", obj.reports.count())

    @display(
        description="Estado",
        label={
            Comment.Status.PUBLISHED: "success",
            Comment.Status.FLAGGED: "warning",
            Comment.Status.HIDDEN: "danger",
        },
    )
    def show_status(self, obj):
        return obj.status, obj.get_status_display()

    @admin.action(description="Aprobar / Publicar comentarios seleccionados")
    def approve_comments(self, request, queryset):
        count = queryset.update(status=Comment.Status.PUBLISHED)
        self.message_user(request, f"{count} comentario(s) publicado(s).")

    @admin.action(description="Ocultar comentarios seleccionados")
    def hide_comments(self, request, queryset):
        count = queryset.update(status=Comment.Status.HIDDEN)
        self.message_user(request, f"{count} comentario(s) ocultado(s).")

    @admin.action(description="Marcar seleccionados como reportados")
    def flag_comments(self, request, queryset):
        count = queryset.update(status=Comment.Status.FLAGGED)
        self.message_user(request, f"{count} comentario(s) marcado(s) para revisión.")


@admin.register(CommentReport)
class CommentReportAdmin(ModelAdmin):
    list_display = (
        "id",
        "comment",
        "reporter",
        "reason",
        "show_status",
        "created_at",
    )
    list_filter = ("status", "reason", "created_at")
    search_fields = ("comment__body", "reporter__username", "details")
    readonly_fields = ("comment", "reporter", "reason", "details", "created_at")
    actions = ("hide_comment_and_review", "dismiss_and_keep_published")

    @display(
        description="Estado",
        label={
            CommentReport.Status.PENDING: "warning",
            CommentReport.Status.REVIEWED: "success",
            CommentReport.Status.DISMISSED: "info",
        },
    )
    def show_status(self, obj):
        return obj.status, obj.get_status_display()

    @admin.action(description="Ocultar comentario y marcar reporte como revisado")
    def hide_comment_and_review(self, request, queryset):
        comment_ids = list(queryset.values_list("comment_id", flat=True))
        Comment.objects.filter(id__in=comment_ids).update(status=Comment.Status.HIDDEN)
        count = queryset.update(status=CommentReport.Status.REVIEWED)
        self.message_user(
            request,
            f"{count} reporte(s) resuelto(s) y comentario(s) ocultado(s).",
        )

    @admin.action(description="Desestimar reporte y mantener comentario publicado")
    def dismiss_and_keep_published(self, request, queryset):
        comment_ids = list(queryset.values_list("comment_id", flat=True))
        Comment.objects.filter(id__in=comment_ids, status=Comment.Status.FLAGGED).update(
            status=Comment.Status.PUBLISHED
        )
        count = queryset.update(status=CommentReport.Status.DISMISSED)
        self.message_user(
            request,
            f"{count} reporte(s) desestimado(s) y comentario(s) mantenido(s) publicado(s).",
        )


@admin.register(LiveEvent)
class LiveEventAdmin(ModelAdmin):
    list_display = ("title", "event_type", "starts_at", "ends_at", "is_active")
    list_filter = ("is_active", "event_type", "starts_at")
    list_editable = ("is_active",)
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title", "description")
    fieldsets = (
        (
            "Evento en Vivo",
            {
                "fields": ("title", "slug", "event_type", "description"),
            },
        ),
        (
            "Programación y Banner",
            {
                "fields": ("starts_at", "ends_at", "is_active", "banner_cta_text", "stream_or_info_url"),
            },
        ),
    )


@admin.register(ScheduleEvent)
class ScheduleEventAdmin(ModelAdmin):
    list_display = (
        "event_date",
        "title",
        "show_status",
        "category",
        "location",
        "is_published",
    )
    list_filter = ("status", "category", "is_published", "event_date", "members")
    list_editable = ("is_published",)
    search_fields = ("title", "location", "description")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("members",)
    date_hierarchy = "event_date"
    actions = ("mark_as_confirmed", "mark_as_rumor", "mark_as_cancelled")
    fieldsets = (
        (
            "Información Principal",
            {
                "fields": ("title", "slug", "status", "category", "is_published"),
            },
        ),
        (
            "Fecha, Hora y Lugar",
            {
                "fields": ("event_date", "end_date", "event_time", "timezone_label", "location"),
            },
        ),
        (
            "Integrantes y Detalles",
            {
                "fields": ("members", "description", "source_url", "live_event"),
            },
        ),
    )

    @display(
        description="Estado",
        label={
            ScheduleEvent.Status.CONFIRMED: "success",
            ScheduleEvent.Status.RUMOR: "warning",
            ScheduleEvent.Status.CANCELLED: "danger",
        },
    )
    def show_status(self, obj):
        return obj.status, obj.get_status_display()

    @admin.action(description="Marcar seleccionadas como Confirmado")
    def mark_as_confirmed(self, request, queryset):
        count = queryset.update(status=ScheduleEvent.Status.CONFIRMED)
        self.message_user(request, f"{count} actividad(es) marcada(s) como Confirmado.")

    @admin.action(description="Marcar seleccionadas como Rumor")
    def mark_as_rumor(self, request, queryset):
        count = queryset.update(status=ScheduleEvent.Status.RUMOR)
        self.message_user(request, f"{count} actividad(es) marcada(s) como Rumor.")

    @admin.action(description="Marcar seleccionadas como Cancelado / Pospuesto")
    def mark_as_cancelled(self, request, queryset):
        count = queryset.update(status=ScheduleEvent.Status.CANCELLED)
        self.message_user(request, f"{count} actividad(es) marcada(s) como Cancelado / Pospuesto.")
