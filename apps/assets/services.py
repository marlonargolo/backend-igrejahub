from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext

from .models import Asset


def get_assets_queryset(organization_id):
    """Mesmo padrão de escopo de apps.members.services.get_members_queryset."""
    qs = Asset.objects.filter(organization_id=organization_id)

    if SecurityUtils.can_view_all():
        return qs

    congregation_id = TenantContext.get_current_congregation_id()
    if congregation_id is not None:
        return qs.filter(congregation_id=congregation_id)

    if TenantContext.is_main_church_access_denied():
        return qs.none()

    church_id = SecurityUtils.get_effective_church_id()
    if church_id is None:
        return qs.none()
    return qs.filter(church_id=church_id)
