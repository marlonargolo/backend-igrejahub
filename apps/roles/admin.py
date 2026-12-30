from django.contrib import admin

from .models import Role, RolePermission


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    # Não dá pra usar filter_horizontal aqui: a M2M "permissions" tem through
    # explícito (RolePermission), então a edição de vínculos é feita abaixo,
    # via RolePermission mesmo.
    list_display = ("id", "name", "active", "system")
    search_fields = ("name",)


@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):
    list_display = ("id", "role", "permission")
    list_filter = ("role",)
