from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

handler404 = "apps.common.exceptions.django_404_handler"
handler500 = "apps.common.exceptions.django_500_handler"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.authentication.urls")),
    path("api/users/", include("apps.users.urls")),
    path("api/roles/", include("apps.roles.urls")),
    path("api/permissions/", include("apps.permissions.urls")),
    path("api/organizations/", include("apps.organizations.urls")),
    path("api/churches/", include("apps.churches.urls")),
    path("api/congregations/", include("apps.congregations.urls")),
    path("api/members/", include("apps.members.urls")),
    path("api/finance/", include("apps.finance.urls")),
    path("api/accounting/", include("apps.accounting.urls")),
    path("api/assets/", include("apps.assets.urls")),
    path("api/asset-categories/", include("apps.assets.category_urls")),
    path("api/documents/", include("apps.documents.urls")),
    path("api/support/tickets/", include("apps.support.urls")),
    path("api/reports/", include("apps.reports.urls")),
    path("api/audit/", include("apps.audit.urls")),
    path("api/modules/", include("apps.modules.urls")),
    path("api/plans/", include("apps.plans.urls")),
    path("api/notifications/", include("apps.notifications.urls")),
    path("api/dashboard/", include("apps.dashboard.urls")),
    path("api/admin/", include("apps.platform_admin.urls")),
    path("api/billing/", include("apps.billing.urls")),
    re_path(r"^uploads/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]
