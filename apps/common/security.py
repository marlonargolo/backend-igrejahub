"""Equivalente ao SecurityUtils do backend anterior."""

from apps.common.tenant import TenantContext


class SecurityUtils:
    @staticmethod
    def is_root(user=None):
        if user is not None:
            return user.has_permission("ROOT_ACCESS")
        return False

    @staticmethod
    def can_view_all():
        """ROOT em modo global (sem Igreja filtrada) enxerga tudo da
        organização, sem filtro de Igreja/Congregação."""
        return TenantContext.is_root_global_mode()

    @staticmethod
    def get_effective_church_id():
        return TenantContext.get_current_church_id()

    @staticmethod
    def get_current_user_id():
        return TenantContext.get_current_user_id()

    @staticmethod
    def get_current_user_email():
        return TenantContext.get_current_user_email()
