from django.contrib import admin

from .models import Church


@admin.register(Church)
class ChurchAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "city", "state", "status", "plan", "organization_id")
    list_filter = ("status", "state")
    search_fields = ("name", "city", "cnpj")
