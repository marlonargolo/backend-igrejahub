from django.contrib import admin

from .models import Member, MemberDocument, MemberTransfer


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "church_id", "congregation_id", "status", "deleted")
    list_filter = ("status", "deleted")
    search_fields = ("name", "email", "cpf")


admin.site.register(MemberTransfer)
admin.site.register(MemberDocument)
