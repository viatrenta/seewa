from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Era, Member


@admin.register(Era)
class EraAdmin(ModelAdmin):
    list_display = ("name", "year_start", "year_end", "accent_color", "order")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "description")


@admin.register(Member)
class MemberAdmin(ModelAdmin):
    list_display = ("stage_name", "full_name", "role", "accent_color", "order")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("stage_name",)}
    search_fields = ("stage_name", "full_name", "role")
