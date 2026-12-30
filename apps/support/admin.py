from django.contrib import admin

from .models import SupportMessage, SupportTicket


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "church_id", "category", "priority", "status")
    list_filter = ("status", "category", "priority")
    search_fields = ("title",)


admin.site.register(SupportMessage)
