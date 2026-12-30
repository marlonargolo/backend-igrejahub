from django.db.models import Q

from apps.audit.services import log_action
from apps.common.exceptions import BusinessException
from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext
from apps.congregations.models import Congregation

from .models import Member, MemberTransfer


def get_members_queryset(organization_id):
    """Contexto de Congregação (TenantContext) SEMPRE vence, independente de
    qualquer parâmetro de escopo de relatório — não dá pra escapar de uma
    Congregação "entrada" pedindo dados da Igreja toda."""
    qs = Member.objects.filter(organization_id=organization_id, deleted=False)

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


def transfer_member(member, to_congregation_id, reason):
    if to_congregation_id is not None:
        belongs = Congregation.objects.filter(
            organization_id=member.organization_id, id=to_congregation_id, church_id=member.church_id
        ).exists()
        if not belongs:
            raise BusinessException("A congregação destino não pertence à mesma Igreja do membro.")

    from_congregation_id = member.congregation_id
    if to_congregation_id == from_congregation_id:
        raise BusinessException(
            "O membro já está na sede." if to_congregation_id is None else "O membro já está nesta congregação."
        )

    member.congregation_id = to_congregation_id
    member.save(update_fields=["congregation_id"])

    transfer = MemberTransfer.objects.create(
        organization_id=member.organization_id,
        church_id=member.church_id,
        member_id=member.id,
        from_congregation_id=from_congregation_id,
        to_congregation_id=to_congregation_id,
        reason=reason,
        transferred_by=TenantContext.get_current_user_id(),
    )

    log_action(
        "TRANSFER_MEMBER", "MEMBER", member.id,
        {"congregationId": from_congregation_id}, {"congregationId": to_congregation_id},
    )
    return transfer


def get_transfers_queryset(organization_id):
    qs = MemberTransfer.objects.filter(organization_id=organization_id)
    if SecurityUtils.can_view_all():
        return qs
    congregation_id = TenantContext.get_current_congregation_id()
    if congregation_id is not None:
        return qs.filter(
            Q(from_congregation_id=congregation_id) | Q(to_congregation_id=congregation_id)
        )
    church_id = SecurityUtils.get_effective_church_id()
    if church_id is None:
        return qs.none()
    return qs.filter(church_id=church_id)
