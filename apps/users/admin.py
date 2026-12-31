from django.contrib import admin

from .models import User, UserChurchAccess, UserCongregationAccess, UserPermission, UserRole


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    # Não herda de django.contrib.auth.admin.UserAdmin: esse User é
    # AbstractBaseUser puro, com sistema de permissões próprio (roles/
    # individual_permissions), não o auth.Group/Permission do Django.
    # "roles" e "individual_permissions" têm through explícito (UserRole/
    # UserPermission), então não dá pra usar filter_horizontal — os vínculos
    # se editam nos admins de UserRole/UserPermission abaixo.
    list_display = ("id", "email", "name", "organization_id", "church_id", "congregation_id", "active", "deleted")
    list_filter = ("active", "verified", "deleted")
    search_fields = ("email", "name")
    exclude = ("password",)


admin.site.register(UserRole)
admin.site.register(UserPermission)
admin.site.register(UserChurchAccess)
admin.site.register(UserCongregationAccess)
