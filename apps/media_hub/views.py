from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from apps.wiki.models import Era, Member

from .models import MediaItem


def gallery_list_view(request):
    member_slug = request.GET.get("integrante", "").strip()
    era_slug = request.GET.get("era", "").strip()
    year_param = request.GET.get("anio", "").strip()
    kind_param = request.GET.get("tipo", "").strip()

    queryset = MediaItem.objects.select_related("era", "uploaded_by").prefetch_related("members")

    active_member = None
    active_era = None
    active_year = None
    active_kind = ""

    if member_slug:
        active_member = Member.objects.filter(slug=member_slug).first()
        if active_member:
            queryset = queryset.filter(members=active_member)

    if era_slug:
        active_era = Era.objects.filter(slug=era_slug).first()
        if active_era:
            queryset = queryset.filter(era=active_era)

    if year_param.isdigit():
        active_year = int(year_param)
        queryset = queryset.filter(year=active_year)

    if kind_param == "fotos":
        active_kind = "fotos"
        queryset = queryset.filter(
            media_type__in=[MediaItem.MediaType.IMAGE_UPLOAD, MediaItem.MediaType.IMAGE_URL]
        )
    elif kind_param == "videos":
        active_kind = "videos"
        queryset = queryset.filter(media_type=MediaItem.MediaType.VIDEO_EMBED)

    paginator = Paginator(queryset, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    available_years = list(
        MediaItem.objects.exclude(year__isnull=True)
        .values_list("year", flat=True)
        .distinct()
        .order_by("-year")
    )

    context = {
        "page_obj": page_obj,
        "items": page_obj.object_list,
        "members": Member.objects.all(),
        "eras": Era.objects.all(),
        "available_years": available_years,
        "active_member": active_member,
        "active_era": active_era,
        "active_year": active_year,
        "active_kind": active_kind,
    }

    if getattr(request, "htmx", False):
        return render(request, "media_hub/partials/gallery_grid.html", context)

    return render(request, "media_hub/gallery_list.html", context)


def media_detail_view(request, slug):
    item = get_object_or_404(
        MediaItem.objects.select_related("era", "uploaded_by").prefetch_related("members"),
        slug=slug,
    )
    related_items = (
        MediaItem.objects.exclude(pk=item.pk)
        .select_related("era")
        .prefetch_related("members")[:4]
    )
    return render(
        request,
        "media_hub/media_detail.html",
        {
            "item": item,
            "related_items": related_items,
        },
    )
