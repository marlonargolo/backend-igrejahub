"""
Equivalente ao PermissionEvaluator do backend anterior.

Decisão (mesma ordem de lá):
  1. ROOT_ACCESS → libera tudo.
  2. Senão, usuário precisa ter a permission string específica.

Isolamento de Igreja/Congregação não é feito aqui (o PermissionEvaluator
Java também não fazia isso na prática — os únicos usos reais eram
`hasPermission(null, 'X')`, sem objeto de domínio) — é feito nos
services/querysets, igual ao backend anterior.
"""

from rest_framework.permissions import BasePermission


def HasPermission(perm_name):
    class _HasPermission(BasePermission):
        message = "Acesso negado"

        def has_permission(self, request, view):
            user = request.user
            if not user or not user.is_authenticated:
                return False
            return user.has_permission("ROOT_ACCESS") or user.has_permission(perm_name)

    _HasPermission.__name__ = f"HasPermission_{perm_name}"
    return _HasPermission
