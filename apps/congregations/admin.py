from django.contrib import admin

from .models import Congregation, CongregationLeader, ServiceSchedule


@admin.register(Congregation)
class CongregationAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "church_id", "city", "state", "status")
    list_filter = ("status", "state")
    search_fields = ("name", "city")


admin.site.register(CongregationLeader)
admin.site.register(ServiceSchedule)
