from django.contrib import admin

from .models import Permission


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "category", "active", "system")
    list_filter = ("category", "active")
    search_fields = ("name",)
