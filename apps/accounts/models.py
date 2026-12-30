from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.core.media_utils import convert_to_webp


class User(AbstractUser):
    """Custom user model for BLINK Community (seewa)."""

    email = models.EmailField("Correo electrónico", unique=True)
    display_name = models.CharField("Nombre visible", max_length=60, blank=True)
    avatar = models.ImageField(
        "Avatar",
        upload_to="accounts/avatars/",
        blank=True,
        null=True,
    )
    bio = models.TextField("Biografía", max_length=300, blank=True)
    bias = models.ForeignKey(
        "wiki.Member",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="fans",
        verbose_name="Bias (Integrante favorita)",
    )
    is_ot4 = models.BooleanField("OT4 (Todas)", default=False)
    favorite_era = models.ForeignKey(
        "wiki.Era",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="fans",
        verbose_name="Era favorita",
    )
    points = models.PositiveIntegerField("Puntos", default=0)

    class Meta:
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"

    def __str__(self) -> str:
        return self.public_name

    @property
    def public_name(self) -> str:
        return self.display_name.strip() or self.username

    @property
    def initials(self) -> str:
        parts = self.public_name.split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return self.public_name[:2].upper()

    @property
    def bias_label(self) -> str:
        if self.is_ot4:
            return "OT4"
        if self.bias_id:
            return self.bias.stage_name
        return ""

    @property
    def bias_badge_classes(self) -> str:
        if self.is_ot4:
            return "border-[#FF007F]/50 bg-gradient-to-r from-[#FF007F]/20 to-[#9B5DE5]/20 text-[#F9A8D4]"
        if self.bias_id:
            return self.bias.badge_classes
        return "border-[#262632] bg-[#18181F] text-[#A1A1AA]"

    @property
    def bias_ring_classes(self) -> str:
        if self.is_ot4:
            return "ring-2 ring-[#FF007F] shadow-[0_0_14px_rgba(255,0,127,0.45)]"
        if self.bias_id:
            return self.bias.ring_classes
        return "ring-1 ring-[#262632]"

    def save(self, *args, **kwargs):
        if self.is_ot4:
            self.bias = None
        if self.avatar and not str(self.avatar.name).lower().endswith(".webp"):
            self.avatar = convert_to_webp(self.avatar, max_width=400, max_height=400)
        super().save(*args, **kwargs)


class Badge(models.Model):
    """Insignias coleccionables por trivias, torneos o participación."""

    name = models.CharField("Nombre", max_length=80)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField("Descripción", blank=True)
    icon = models.CharField("Ícono Lucide", max_length=40, default="sparkles")
    color_hex = models.CharField("Color (hex)", max_length=7, default="#FF007F")
    criteria_type = models.CharField("Tipo de criterio", max_length=40, default="manual")

    class Meta:
        ordering = ["name"]
        verbose_name = "Insignia"
        verbose_name_plural = "Insignias"

    def __str__(self) -> str:
        return self.name


class UserBadge(models.Model):
    """Relación de insignias obtenidas por un usuario."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="earned_badges")
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE, related_name="holders")
    awarded_at = models.DateTimeField("Otorgada el", auto_now_add=True)

    class Meta:
        ordering = ["-awarded_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "badge"], name="unique_user_badge"),
        ]
        verbose_name = "Insignia de usuario"
        verbose_name_plural = "Insignias de usuarios"

    def __str__(self) -> str:
        return f"{self.user} — {self.badge}"
