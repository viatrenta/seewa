from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.admin import ModelAdmin
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import Badge, User, UserBadge


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm

    list_display = ("username", "email", "display_name", "bias", "is_ot4", "points", "is_staff")
    list_filter = ("is_ot4", "bias", "is_staff", "is_active")
    search_fields = ("username", "email", "display_name")

    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "Perfil BLINK",
            {
                "fields": ("display_name", "avatar", "bio", "bias", "is_ot4", "favorite_era", "points"),
            },
        ),
    )


@admin.register(Badge)
class BadgeAdmin(ModelAdmin):
    list_display = ("name", "slug", "icon", "color_hex", "criteria_type")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "description")


@admin.register(UserBadge)
class UserBadgeAdmin(ModelAdmin):
    list_display = ("user", "badge", "awarded_at")
    autocomplete_fields = ("user", "badge")
