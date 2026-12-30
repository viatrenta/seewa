import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.wiki.models import Member

from .forms import ProfileUpdateForm


@login_required
def profile_view(request):
    earned_badges = request.user.earned_badges.select_related("badge")
    members = Member.objects.all()
    return render(
        request,
        "accounts/profile.html",
        {
            "profile_user": request.user,
            "earned_badges": earned_badges,
            "members": members,
        },
    )


@login_required
def profile_edit_view(request):
    if request.method == "POST":
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Tu perfil BLINK se actualizó correctamente.")
            return redirect("accounts:profile")
    else:
        form = ProfileUpdateForm(instance=request.user)

    return render(request, "accounts/profile_edit.html", {"form": form})


@login_required
@require_POST
def select_bias_view(request):
    """Permite seleccionar Bias (Jisoo, Jennie, Rosé, Lisa u OT4) vía HTMX o POST normal."""
    choice = request.POST.get("bias", "").strip().lower()
    user = request.user

    if choice == "ot4":
        user.is_ot4 = True
        user.bias = None
        user.save(update_fields=["is_ot4", "bias"])
        toast_text = "Bias actualizado: ahora eres OT4."
    else:
        member = get_object_or_404(Member, slug=choice)
        user.is_ot4 = False
        user.bias = member
        user.save(update_fields=["is_ot4", "bias"])
        toast_text = f"Bias actualizado: ahora tu Bias es {member.stage_name}."

    if request.htmx:
        members = Member.objects.all()
        response = render(
            request,
            "partials/bias_grid.html",
            {"members": members},
        )
        response["HX-Trigger"] = json.dumps(
            {"showToast": {"message": toast_text, "level": "info"}}
        )
        return response

    messages.info(request, toast_text)
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    return redirect(next_url)
