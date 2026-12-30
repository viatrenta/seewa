from django.db.models import Q
from django.shortcuts import render

from apps.wiki.models import Era, Member


def home_view(request):
    members = Member.objects.all()
    return render(
        request,
        "core/home.html",
        {
            "members": members,
        },
    )


def search_view(request):
    query = request.GET.get("q", "").strip()
    members = Member.objects.none()
    eras = Era.objects.none()

    if query:
        members = Member.objects.filter(
            Q(stage_name__icontains=query)
            | Q(full_name__icontains=query)
            | Q(role__icontains=query)
            | Q(bio__icontains=query)
        )
        eras = Era.objects.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    return render(
        request,
        "core/search.html",
        {
            "query": query,
            "members": members,
            "eras": eras,
        },
    )


def privacy_view(request):
    return render(request, "core/privacy.html")


def terms_view(request):
    return render(request, "core/terms.html")


def coming_soon_view(request, section_title, section_description, phase_label):
    return render(
        request,
        "core/coming_soon.html",
        {
            "section_title": section_title,
            "section_description": section_description,
            "phase_label": phase_label,
        },
    )
