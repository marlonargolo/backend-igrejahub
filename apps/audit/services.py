"""Equivalente ao AuditLogService do backend anterior. NUNCA deve derrubar
a operação de negócio que o chamou."""

import logging

from apps.common.tenant import TenantContext

from .models import AuditLog

logger = logging.getLogger(__name__)


def log_action(action, entity_type, entity_id, old_values=None, new_values=None, request=None):
    try:
        AuditLog.objects.create(
            organization_id=TenantContext.get_current_tenant(),
            church_id=TenantContext.get_current_church_id(),
            user_id=TenantContext.get_current_user_id(),
            user_email=TenantContext.get_current_user_email(),
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_values=old_values,
            new_values=new_values,
            ip=request.META.get("REMOTE_ADDR") if request else None,
            user_agent=request.META.get("HTTP_USER_AGENT") if request else None,
        )
    except Exception:
        logger.warning("Falha ao gravar log de auditoria (ação=%s, entidade=%s/%s)", action, entity_type, entity_id, exc_info=True)
