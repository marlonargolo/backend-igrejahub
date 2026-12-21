from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext

from .models import Congregation


def get_congregations_queryset(organization_id):
    qs = Congregation.objects.filter(organization_id=organization_id)
    if SecurityUtils.can_view_all():
        return qs
    congregation_id = TenantContext.get_current_congregation_id()
    if congregation_id is not None:
        return qs.filter(id=congregation_id)
    church_id = SecurityUtils.get_effective_church_id()
    if church_id is None:
        return qs.none()
    return qs.filter(church_id=church_id)
