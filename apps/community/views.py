import calendar
import datetime
import json
from collections import OrderedDict

from django.contrib.auth.decorators import login_required
from django.contrib.contenttypes.models import ContentType
from django.db.models import Count, Prefetch, Q
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core.security import is_honeypot_triggered, rate_limit
from apps.wiki.models import Member

from .models import Comment, CommentReport, LiveEvent, ScheduleEvent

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


SPANISH_MONTHS = [
    "",
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
]

SPANISH_MONTHS_SHORT = [
    "",
    "ENE",
    "FEB",
    "MAR",
    "ABR",
    "MAY",
    "JUN",
    "JUL",
    "AGO",
    "SEP",
    "OCT",
    "NOV",
    "DIC",
]

WEEKDAYS_SHORT = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


def _parse_int(raw_value, default: int, min_val: int, max_val: int) -> int:
    try:
        parsed = int(raw_value)
    except (TypeError, ValueError):
        return default
    return max(min_val, min(max_val, parsed))


def schedule_calendar_view(request):
    """Calendario híbrido de actividades de BLACKPINK (Confirmadas y Rumores)."""
    today = timezone.localdate()

    view_mode = request.GET.get("view", "calendar").strip().lower()
    if view_mode not in ("calendar", "list"):
        view_mode = "calendar"

    scope = request.GET.get("scope", "upcoming").strip().lower()
    if scope not in ("upcoming", "all"):
        scope = "upcoming"

    year = _parse_int(request.GET.get("year"), today.year, 2016, 2035)
    month = _parse_int(request.GET.get("month"), today.month, 1, 12)

    status_filter = request.GET.get("status", "").strip().lower()
    valid_statuses = {choice[0] for choice in ScheduleEvent.Status.choices}
    if status_filter not in valid_statuses:
        status_filter = ""

    category_filter = request.GET.get("category", "").strip().lower()
    valid_categories = {choice[0] for choice in ScheduleEvent.Category.choices}
    if category_filter not in valid_categories:
        category_filter = ""

    member_filter = request.GET.get("member", "").strip().lower()

    base_qs = (
        ScheduleEvent.objects.filter(is_published=True)
        .select_related("live_event")
        .prefetch_related("members")
        .order_by("event_date", "event_time", "title")
    )

    if status_filter:
        base_qs = base_qs.filter(status=status_filter)
    if category_filter:
        base_qs = base_qs.filter(category=category_filter)
    if member_filter == "ot4":
        base_qs = base_qs.annotate(_member_count=Count("members")).filter(
            Q(_member_count=0) | Q(_member_count__gte=4)
        )
    elif member_filter:
        base_qs = base_qs.filter(members__slug=member_filter).distinct()

    # Month boundaries & navigation
    last_day_num = calendar.monthrange(year, month)[1]
    first_day = datetime.date(year, month, 1)
    last_day = datetime.date(year, month, last_day_num)

    if month == 1:
        prev_year, prev_month = year - 1, 12
    else:
        prev_year, prev_month = year, month - 1

    if month == 12:
        next_year, next_month = year + 1, 1
    else:
        next_year, next_month = year, month + 1

    # Optional pre-selected day (e.g., from global search link)
    selected_day_iso = ""
    raw_day = request.GET.get("day", "").strip()
    if raw_day.isdigit():
        day_num = int(raw_day)
        if 1 <= day_num <= last_day_num:
            selected_day_iso = datetime.date(year, month, day_num).isoformat()

    # Events overlapping the displayed month
    month_events = list(
        base_qs.filter(event_date__lte=last_day).filter(
            Q(end_date__gte=first_day) | Q(end_date__isnull=True, event_date__gte=first_day)
        )
    )

    events_by_day: dict[datetime.date, list[ScheduleEvent]] = {}
    for ev in month_events:
        ev_start = max(ev.event_date, first_day)
        ev_end = min(ev.end_date or ev.event_date, last_day)
        covered_isos = []
        cursor = ev_start
        while cursor <= ev_end:
            events_by_day.setdefault(cursor, []).append(ev)
            covered_isos.append(cursor.isoformat())
            cursor += datetime.timedelta(days=1)
        ev.covered_dates_csv = "," + ",".join(covered_isos) + ","
        ev.month_short = SPANISH_MONTHS_SHORT[ev.event_date.month]
        ev.member_list = list(ev.members.all())

    cal = calendar.Calendar(firstweekday=0)
    calendar_weeks = []
    day_labels_map = {}
    for week in cal.monthdatescalendar(year, month):
        week_cells = []
        for cell_date in week:
            in_month = cell_date.month == month
            cell_events = events_by_day.get(cell_date, []) if in_month else []
            iso = cell_date.isoformat()
            if in_month:
                day_labels_map[iso] = f"{cell_date.day} de {SPANISH_MONTHS[month]} {year}"
            week_cells.append(
                {
                    "date": cell_date,
                    "day": cell_date.day,
                    "iso": iso,
                    "in_month": in_month,
                    "is_today": cell_date == today,
                    "events": cell_events,
                    "has_confirmed": any(e.is_confirmed for e in cell_events),
                    "has_rumor": any(e.is_rumor for e in cell_events),
                    "has_cancelled": any(e.is_cancelled for e in cell_events),
                }
            )
        calendar_weeks.append(week_cells)

    # Chronological list view grouped by Year -> Month -> Day
    grouped_years = []
    list_total_count = 0
    if view_mode == "list":
        list_qs = base_qs
        if scope == "upcoming":
            list_qs = list_qs.filter(Q(event_date__gte=today) | Q(end_date__gte=today))
        list_events = list(list_qs[:200])
        list_total_count = len(list_events)

        years_map: OrderedDict[int, OrderedDict[int, list[ScheduleEvent]]] = OrderedDict()
        for ev in list_events:
            ev.month_short = SPANISH_MONTHS_SHORT[ev.event_date.month]
            ev.member_list = list(ev.members.all())
            y = ev.event_date.year
            m = ev.event_date.month
            years_map.setdefault(y, OrderedDict()).setdefault(m, []).append(ev)

        for y, months_dict in years_map.items():
            months_list = [
                {
                    "month": m,
                    "month_name": SPANISH_MONTHS[m],
                    "events": evs,
                }
                for m, evs in months_dict.items()
            ]
            grouped_years.append({"year": y, "months": months_list})

    context = {
        "view_mode": view_mode,
        "scope": scope,
        "year": year,
        "month": month,
        "month_name": SPANISH_MONTHS[month],
        "today": today,
        "prev_year": prev_year,
        "prev_month": prev_month,
        "next_year": next_year,
        "next_month": next_month,
        "weekdays_short": WEEKDAYS_SHORT,
        "calendar_weeks": calendar_weeks,
        "month_events": month_events,
        "selected_day_iso": selected_day_iso,
        "day_labels_json": json.dumps(day_labels_map),
        "grouped_years": grouped_years,
        "list_total_count": list_total_count,
        "status_filter": status_filter,
        "category_filter": category_filter,
        "member_filter": member_filter,
        "status_choices": ScheduleEvent.Status.choices,
        "category_choices": ScheduleEvent.Category.choices,
        "members": Member.objects.all(),
    }

    if getattr(request, "htmx", False):
        return render(request, "community/partials/calendar_content.html", context)

    return render(request, "community/calendar.html", context)
