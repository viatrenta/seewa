from django.shortcuts import get_object_or_404, render

from .models import Era, Member


def wiki_home(request):
    members = Member.objects.all()
    eras = Era.objects.all()
    return render(
        request,
        "wiki/wiki_home.html",
        {
            "members": members,
            "eras": eras,
        },
    )


def member_detail(request, slug):
    member = get_object_or_404(Member, slug=slug)
    other_members = Member.objects.exclude(pk=member.pk)
    return render(
        request,
        "wiki/member_detail.html",
        {
            "member": member,
            "other_members": other_members,
        },
    )
