from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("id", "created_at", "user_email", "action", "entity_type", "entity_id", "church_id")
    list_filter = ("action", "entity_type")
    search_fields = ("user_email", "entity_type")
    date_hierarchy = "created_at"
