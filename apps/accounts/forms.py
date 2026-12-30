from allauth.account.forms import SignupForm
from django import forms

from apps.wiki.models import Era, Member

from .models import User

INPUT_CLASSES = (
    "w-full rounded-xl border border-[#262632] bg-[#0B0B0F] px-4 py-2.5 "
    "text-sm text-[#F8F9FA] placeholder-[#71717A] transition "
    "focus:border-[#FF007F] focus:outline-none focus:ring-2 focus:ring-[#FF007F]/25"
)


class BlinkSignupForm(SignupForm):
    """Formulario de registro extendido con nombre visible opcional."""

    display_name = forms.CharField(
        max_length=60,
        required=False,
        label="Nombre visible (opcional)",
        widget=forms.TextInput(
            attrs={
                "placeholder": "Cómo quieres aparecer en la comunidad",
                "class": INPUT_CLASSES,
            }
        ),
    )

    def save(self, request):
        user = super().save(request)
        user.display_name = self.cleaned_data.get("display_name", "").strip()
        user.save(update_fields=["display_name"])
        return user


class ProfileUpdateForm(forms.ModelForm):
    """Formulario de edición de perfil del usuario."""

    bias_choice = forms.ChoiceField(
        label="Tu Bias",
        required=False,
        widget=forms.Select(attrs={"class": INPUT_CLASSES}),
    )

    class Meta:
        model = User
        fields = ["display_name", "bio", "avatar", "favorite_era"]
        widgets = {
            "display_name": forms.TextInput(
                attrs={"placeholder": "Tu apodo BLINK", "class": INPUT_CLASSES}
            ),
            "bio": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Cuéntanos cuál fue tu primera canción o concierto favorito...",
                    "class": INPUT_CLASSES,
                }
            ),
            "avatar": forms.ClearableFileInput(
                attrs={
                    "accept": "image/jpeg,image/png,image/webp",
                    "class": "block w-full text-sm text-[#A1A1AA] file:mr-4 file:rounded-full file:border-0 file:bg-[#18181F] file:px-4 file:py-2 file:text-xs file:font-semibold file:text-[#F4A7BB] hover:file:bg-[#262632]",
                }
            ),
            "favorite_era": forms.Select(attrs={"class": INPUT_CLASSES}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        members = Member.objects.all()
        choices = [("", "Sin elegir todavía"), ("ot4", "OT4 (Todas)")]
        choices.extend((m.slug, m.stage_name) for m in members)
        self.fields["bias_choice"].choices = choices
        self.fields["favorite_era"].queryset = Era.objects.all()
        self.fields["favorite_era"].empty_label = "Sin elegir todavía"

        if self.instance.pk:
            if self.instance.is_ot4:
                self.fields["bias_choice"].initial = "ot4"
            elif self.instance.bias_id:
                self.fields["bias_choice"].initial = self.instance.bias.slug

    def save(self, commit=True):
        user = super().save(commit=False)
        choice = self.cleaned_data.get("bias_choice", "")
        if choice == "ot4":
            user.is_ot4 = True
            user.bias = None
        elif choice:
            user.is_ot4 = False
            user.bias = Member.objects.filter(slug=choice).first()
        else:
            user.is_ot4 = False
            user.bias = None

        if commit:
            user.save()
        return user
