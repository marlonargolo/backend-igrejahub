"""
Equivalente ao TenantContext do backend anterior (era ThreadLocal; aqui usamos
contextvars, que é o equivalente correto para WSGI thread-per-request e
também funciona com ASGI/async).

Populado por resolve_tenant_context() (apps/common/views.py) a cada request
autenticado e lido por services/views/querysets para filtrar por
organização/Igreja/Congregação.
"""

import contextvars

_current_tenant = contextvars.ContextVar("current_tenant", default=None)
_current_church_id = contextvars.ContextVar("current_church_id", default=None)
_current_congregation_id = contextvars.ContextVar("current_congregation_id", default=None)
_current_user_id = contextvars.ContextVar("current_user_id", default=None)
_current_user_email = contextvars.ContextVar("current_user_email", default=None)
_root_global_mode = contextvars.ContextVar("root_global_mode", default=True)
_main_church_access_denied = contextvars.ContextVar("main_church_access_denied", default=False)


class TenantContext:
    @staticmethod
    def get_current_tenant():
        return _current_tenant.get()

    @staticmethod
    def set_current_tenant(value):
        _current_tenant.set(value)

    @staticmethod
    def get_current_church_id():
        return _current_church_id.get()

    @staticmethod
    def set_current_church_id(value):
        _current_church_id.set(value)

    @staticmethod
    def get_current_congregation_id():
        return _current_congregation_id.get()

    @staticmethod
    def set_current_congregation_id(value):
        _current_congregation_id.set(value)

    @staticmethod
    def get_current_user_id():
        return _current_user_id.get()

    @staticmethod
    def set_current_user_id(value):
        _current_user_id.set(value)

    @staticmethod
    def get_current_user_email():
        return _current_user_email.get()

    @staticmethod
    def set_current_user_email(value):
        _current_user_email.set(value)

    @staticmethod
    def is_root_global_mode():
        return _root_global_mode.get()

    @staticmethod
    def set_root_global_mode(value):
        _root_global_mode.set(value)

    @staticmethod
    def is_main_church_access_denied():
        return _main_church_access_denied.get()

    @staticmethod
    def set_main_church_access_denied(value):
        _main_church_access_denied.set(value)

    @staticmethod
    def clear():
        _current_tenant.set(None)
        _current_church_id.set(None)
        _current_congregation_id.set(None)
        _current_user_id.set(None)
        _current_user_email.set(None)
        _root_global_mode.set(True)
        _main_church_access_denied.set(False)
