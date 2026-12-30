from django.db import models
from django.urls import reverse

from apps.core.media_utils import convert_to_webp


class Era(models.Model):
    """Eras musicales de BLACKPINK (para línea de tiempo, discografía y perfil de fans)."""

    name = models.CharField("Nombre de la Era", max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    year_start = models.PositiveSmallIntegerField("Año de inicio")
    year_end = models.PositiveSmallIntegerField("Año de fin", null=True, blank=True)
    description = models.TextField("Descripción", blank=True)
    cover_image = models.ImageField(
        "Banner de la Era",
        upload_to="wiki/eras/",
        blank=True,
        null=True,
    )
    accent_color = models.CharField("Color de acento (hex)", max_length=7, default="#FF007F")
    order = models.PositiveSmallIntegerField("Orden", default=0)

    class Meta:
        ordering = ["order", "year_start"]
        verbose_name = "Era"
        verbose_name_plural = "Eras"

    def __str__(self) -> str:
        return f"{self.name} ({self.year_start})"

    def save(self, *args, **kwargs):
        if self.cover_image and not str(self.cover_image.name).lower().endswith(".webp"):
            self.cover_image = convert_to_webp(self.cover_image, max_width=1400, max_height=700)
        super().save(*args, **kwargs)


class Member(models.Model):
    """Fichas de las integrantes de BLACKPINK (Jisoo, Jennie, Rosé, Lisa)."""

    stage_name = models.CharField("Nombre artístico", max_length=60)
    full_name = models.CharField("Nombre completo", max_length=120, blank=True)
    slug = models.SlugField(max_length=80, unique=True)
    role = models.CharField("Rol en el grupo", max_length=120)
    birth_date = models.DateField("Fecha de nacimiento", null=True, blank=True)
    bio = models.TextField("Biografía", blank=True)
    fun_facts = models.JSONField("Datos curiosos", default=list, blank=True)
    accent_color = models.CharField("Color de acento (hex)", max_length=7, default="#FF007F")
    avatar = models.ImageField(
        "Foto de perfil",
        upload_to="wiki/members/avatars/",
        blank=True,
        null=True,
    )
    cover_image = models.ImageField(
        "Portada",
        upload_to="wiki/members/covers/",
        blank=True,
        null=True,
    )
    social_links = models.JSONField("Redes oficiales", default=dict, blank=True)
    order = models.PositiveSmallIntegerField("Orden", default=0)

    class Meta:
        ordering = ["order", "stage_name"]
        verbose_name = "Integrante"
        verbose_name_plural = "Integrantes"

    def __str__(self) -> str:
        return self.stage_name

    def get_absolute_url(self) -> str:
        return reverse("wiki:member_detail", kwargs={"slug": self.slug})

    @property
    def badge_classes(self) -> str:
        """Exact Tailwind badge classes from DESIGN_SYSTEM.md."""
        mapping = {
            "jisoo": "border-[#9B5DE5]/40 bg-[#9B5DE5]/15 text-[#D8B4FE]",
            "jennie": "border-[#F4A7BB]/40 bg-[#F4A7BB]/15 text-[#F9A8D4]",
            "rose": "border-[#E2A0A0]/40 bg-[#E2A0A0]/15 text-[#F3C6C6]",
            "lisa": "border-[#FACC15]/40 bg-[#FACC15]/15 text-[#FDE047]",
        }
        return mapping.get(
            self.slug,
            "border-[#FF007F]/40 bg-[#FF007F]/15 text-[#F9A8D4]",
        )

    @property
    def ring_classes(self) -> str:
        """Exact Tailwind avatar ring + subtle glow classes from DESIGN_SYSTEM.md."""
        mapping = {
            "jisoo": "ring-2 ring-[#9B5DE5] shadow-[0_0_14px_rgba(155,93,229,0.45)]",
            "jennie": "ring-2 ring-[#F4A7BB] shadow-[0_0_14px_rgba(244,167,187,0.45)]",
            "rose": "ring-2 ring-[#E2A0A0] shadow-[0_0_14px_rgba(226,160,160,0.45)]",
            "lisa": "ring-2 ring-[#FACC15] shadow-[0_0_14px_rgba(250,204,21,0.45)]",
        }
        return mapping.get(
            self.slug,
            "ring-2 ring-[#FF007F] shadow-[0_0_14px_rgba(255,0,127,0.45)]",
        )

    def save(self, *args, **kwargs):
        if self.avatar and not str(self.avatar.name).lower().endswith(".webp"):
            self.avatar = convert_to_webp(self.avatar, max_width=600, max_height=600)
        if self.cover_image and not str(self.cover_image.name).lower().endswith(".webp"):
            self.cover_image = convert_to_webp(self.cover_image, max_width=1600, max_height=700)
        super().save(*args, **kwargs)
