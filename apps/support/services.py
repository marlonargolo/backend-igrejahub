from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext

from .models import SupportMessage, SupportTicket


def get_tickets_queryset(organization_id):
    qs = SupportTicket.objects.filter(organization_id=organization_id)
    if SecurityUtils.can_view_all():
        return qs
    church_id = SecurityUtils.get_effective_church_id()
    if church_id is None:
        return qs.none()
    return qs.filter(church_id=church_id)


def create_ticket(user, title, category, priority, descricao):
    ticket = SupportTicket.objects.create(
        organization_id=TenantContext.get_current_tenant(),
        user_id=user.id,
        church_id=user.church_id,
        title=title,
        category=category,
        priority=priority,
        status="ABERTO",
    )
    SupportMessage.objects.create(
        ticket=ticket,
        autor=user.name,
        texto=descricao,
        tipo="cliente",
    )
    return ticket
