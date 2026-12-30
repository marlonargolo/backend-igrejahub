from django.contrib import admin

from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "church_id", "congregation_id", "deleted")
    list_filter = ("deleted",)
    search_fields = ("title",)
