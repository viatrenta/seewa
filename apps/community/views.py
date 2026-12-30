import json

from django.contrib.auth.decorators import login_required
from django.contrib.contenttypes.models import ContentType
from django.db.models import Prefetch
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.security import is_honeypot_triggered, rate_limit

from .models import Comment, CommentReport, LiveEvent

# Models allowed to receive comments
ALLOWED_COMMENT_MODELS = {
    ("editorial", "newsarticle"),
    ("editorial", "blogpost"),
    ("media_hub", "mediaitem"),
    ("community", "liveevent"),
}


def build_comments_context(request, content_type: ContentType, object_id: int, form_error: str = "") -> dict:
    visible_statuses = [Comment.Status.PUBLISHED, Comment.Status.FLAGGED]
    replies_qs = (
        Comment.objects.filter(status__in=visible_statuses)
        .select_related("user", "user__bias")
        .order_by("created_at")
    )
    top_comments = list(
        Comment.objects.filter(
            content_type=content_type,
            object_id=object_id,
            parent__isnull=True,
            status__in=visible_statuses,
        )
        .select_related("user", "user__bias")
        .prefetch_related(Prefetch("replies", queryset=replies_qs))
        .order_by("-created_at")
    )

    total_count = sum(1 + len(c.replies.all()) for c in top_comments)

    reported_ids = set()
    if request.user.is_authenticated:
        all_ids = []
        for c in top_comments:
            all_ids.append(c.id)
            all_ids.extend(r.id for r in c.replies.all())
        if all_ids:
            reported_ids = set(
                CommentReport.objects.filter(
                    reporter=request.user,
                    comment_id__in=all_ids,
                ).values_list("comment_id", flat=True)
            )

    return {
        "comments": top_comments,
        "comments_count": total_count,
        "content_type_id": content_type.id,
        "object_id": object_id,
        "reported_comment_ids": reported_ids,
        "report_reasons": CommentReport.Reason.choices,
        "form_error": form_error,
        "user": request.user,
        "request": request,
    }


def _hx_toast(response, message: str, level: str = "info"):
    response["HX-Trigger"] = json.dumps({"showToast": {"message": message, "level": level}})
    return response


@login_required
@require_POST
@rate_limit("comment_create", limit=10, period_seconds=60)
def comment_create_view(request):
    if is_honeypot_triggered(request):
        return HttpResponseBadRequest("Solicitud rechazada por protección anti-spam.")
    try:
        content_type_id = int(request.POST.get("content_type_id", "0"))
        object_id = int(request.POST.get("object_id", "0"))
    except ValueError:
        return HttpResponseBadRequest("Parámetros de destino inválidos.")

    content_type = get_object_or_404(ContentType, pk=content_type_id)
    if (content_type.app_label, content_type.model) not in ALLOWED_COMMENT_MODELS:
        return HttpResponseBadRequest("Este contenido no admite comentarios.")

    model_class = content_type.model_class()
    target_obj = get_object_or_404(model_class, pk=object_id)

    body = request.POST.get("body", "").strip()
    parent = None
    parent_id = request.POST.get("parent_id", "").strip()
    if parent_id.isdigit():
        candidate_parent = Comment.objects.filter(
            pk=int(parent_id),
            content_type=content_type,
            object_id=object_id,
            status__in=[Comment.Status.PUBLISHED, Comment.Status.FLAGGED],
        ).first()
        if candidate_parent:
            # Keep thread flat at 1 level of nesting
            parent = candidate_parent.parent or candidate_parent

    if len(body) < 2:
        ctx = build_comments_context(
            request,
            content_type,
            object_id,
            form_error="Escribe un comentario de al menos 2 caracteres.",
        )
        response = render(request, "community/partials/comments_section.html", ctx)
        return _hx_toast(response, "Tu comentario es demasiado corto.", "warning")

    if len(body) > 1500:
        ctx = build_comments_context(
            request,
            content_type,
            object_id,
            form_error="El comentario no puede superar los 1500 caracteres.",
        )
        response = render(request, "community/partials/comments_section.html", ctx)
        return _hx_toast(response, "El comentario supera el límite de 1500 caracteres.", "warning")

    Comment.objects.create(
        user=request.user,
        content_type=content_type,
        object_id=object_id,
        parent=parent,
        body=body,
        status=Comment.Status.PUBLISHED,
    )

    if getattr(request, "htmx", False):
        ctx = build_comments_context(request, content_type, object_id)
        template_name = (
            "community/partials/live_event_feed.html"
            if request.POST.get("live_mode") == "1"
            else "community/partials/comments_section.html"
        )
        response = render(request, template_name, ctx)
        return _hx_toast(response, "Comentario publicado.", "success")

    return redirect(target_obj.get_absolute_url())


@login_required
@require_POST
@rate_limit("comment_report", limit=15, period_seconds=60)
def comment_report_view(request, pk: int):
    comment = get_object_or_404(Comment, pk=pk)

    if comment.user_id == request.user.id:
        if getattr(request, "htmx", False):
            response = render(
                request,
                "community/partials/report_button.html",
                {"comment": comment, "already_reported": False},
            )
            return _hx_toast(response, "No puedes reportar tu propio comentario.", "warning")
        return HttpResponseForbidden("No puedes reportar tu propio comentario.")

    reason = request.POST.get("reason", CommentReport.Reason.OTHER).strip()
    valid_reasons = {choice[0] for choice in CommentReport.Reason.choices}
    if reason not in valid_reasons:
        reason = CommentReport.Reason.OTHER

    details = request.POST.get("details", "").strip()[:500]

    _, created = CommentReport.objects.get_or_create(
        comment=comment,
        reporter=request.user,
        defaults={"reason": reason, "details": details},
    )

    if created and comment.status == Comment.Status.PUBLISHED:
        comment.status = Comment.Status.FLAGGED
        comment.save(update_fields=["status", "updated_at"])

    if getattr(request, "htmx", False):
        response = render(
            request,
            "community/partials/report_button.html",
            {"comment": comment, "already_reported": True},
        )
        msg = (
            "Comentario reportado. Gracias por ayudar a cuidar la comunidad."
            if created
            else "Ya habías reportado este comentario."
        )
        return _hx_toast(response, msg, "info")

    return redirect(request.META.get("HTTP_REFERER", "/"))


def live_event_detail_view(request, slug: str):
    event = get_object_or_404(LiveEvent, slug=slug)
    content_type = ContentType.objects.get_for_model(LiveEvent)
    comments_ctx = build_comments_context(request, content_type, event.pk)
    return render(
        request,
        "community/live_event_detail.html",
        {
            "event": event,
            **comments_ctx,
        },
    )


def live_event_feed_view(request, slug: str):
    """Lightweight HTMX polling endpoint (every 12s) returning only the live comments list."""
    event = get_object_or_404(LiveEvent, slug=slug)
    content_type = ContentType.objects.get_for_model(LiveEvent)
    comments_ctx = build_comments_context(request, content_type, event.pk)
    return render(
        request,
        "community/partials/live_event_feed.html",
        {
            "event": event,
            **comments_ctx,
        },
    )


@login_required
@require_POST
def comment_delete_view(request, pk: int):
    comment = get_object_or_404(Comment, pk=pk)
    if comment.user_id != request.user.id and not request.user.is_staff:
        return HttpResponseForbidden("No tienes permisos para eliminar este comentario.")

    content_type = comment.content_type
    object_id = comment.object_id

    comment.status = Comment.Status.HIDDEN
    comment.save(update_fields=["status", "updated_at"])

    if getattr(request, "htmx", False):
        ctx = build_comments_context(request, content_type, object_id)
        response = render(request, "community/partials/comments_section.html", ctx)
        return _hx_toast(response, "Comentario eliminado.", "info")

    return redirect(request.META.get("HTTP_REFERER", "/"))


def live_event_detail_view(request, slug: str):
    event = get_object_or_404(LiveEvent, slug=slug)
    content_type = ContentType.objects.get_for_model(LiveEvent)
    comments_ctx = build_comments_context(request, content_type, event.pk)
    return render(
        request,
        "community/live_event_detail.html",
        {
            "event": event,
            **comments_ctx,
        },
    )


def live_event_feed_view(request, slug: str):
    """Lightweight HTMX polling endpoint (every 12s) returning only the live comments list."""
    event = get_object_or_404(LiveEvent, slug=slug)
    content_type = ContentType.objects.get_for_model(LiveEvent)
    comments_ctx = build_comments_context(request, content_type, event.pk)
    return render(
        request,
        "community/partials/live_event_feed.html",
        {
            "event": event,
            **comments_ctx,
        },
    )
