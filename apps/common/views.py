"""
Resolução de tenant equivalente ao TenantIsolationFilter do backend anterior.

Diferença estrutural necessária: no Spring, o filtro de autenticação roda
ANTES do filtro de tenant na mesma cadeia de filtros do servlet. No Django +
DRF, a autenticação (JWT) só é resolvida dentro do dispatch da view
(`perform_authentication`), não num middleware do Django — por isso a
resolução de tenant é feita aqui, em `initial()` de uma view base, logo
após `super().initial()` ter autenticado e checado as permissões.
"""

from apps.common.tenant import TenantContext
from rest_framework.generics import GenericAPIView
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet


def _resolve_entered_congregation_id(request, org_id, church_id):
    """Equivalente a resolveEnteredCongregationId: ROOT só "entra" numa
    Congregação que realmente pertence à (organização, Igreja) resolvida."""
    from apps.congregations.models import Congregation

    if church_id is None:
        return None
    header = request.headers.get("X-Congregation-Id")
    if not header or not header.strip():
        return None
    try:
        candidate = int(header.strip())
    except (TypeError, ValueError):
        return None
    if Congregation.objects.filter(
        organization_id=org_id, id=candidate, church_id=church_id
    ).exists():
        return candidate
    return None


def resolve_tenant_context(request, user):
    from apps.users.models import UserCongregationAccess

    TenantContext.set_current_tenant(user.organization_id)
    TenantContext.set_current_user_id(user.id)
    TenantContext.set_current_user_email(user.email)

    if user.has_permission("ROOT_ACCESS"):
        root_mode = request.headers.get("X-Root-Mode")
        church_id_hdr = request.headers.get("X-Church-Id")
        is_filtered = (root_mode or "").lower() == "filtered"

        resolved_church_id = None
        if is_filtered and church_id_hdr:
            try:
                resolved_church_id = int(church_id_hdr.strip())
            except (TypeError, ValueError):
                resolved_church_id = None

        TenantContext.set_current_church_id(resolved_church_id)
        TenantContext.set_root_global_mode(resolved_church_id is None)

        TenantContext.set_current_congregation_id(
            _resolve_entered_congregation_id(request, user.organization_id, resolved_church_id)
        )
        TenantContext.set_main_church_access_denied(False)
        return

    # Não-ROOT: churchId sempre vem do próprio usuário (JWT), nunca do header.
    TenantContext.set_root_global_mode(False)
    TenantContext.set_current_church_id(user.church_id)

    if user.congregation_id is not None:
        # Usuário fixo numa Congregação (ex.: pastor_congregacao, membro).
        TenantContext.set_current_congregation_id(user.congregation_id)
        TenantContext.set_main_church_access_denied(False)
        return

    resolved_cong_id = None
    cong_id_hdr = request.headers.get("X-Congregation-Id")
    if cong_id_hdr:
        try:
            candidate = int(cong_id_hdr.strip())
        except (TypeError, ValueError):
            candidate = None
        if candidate is not None and UserCongregationAccess.objects.filter(
            user=user, congregation_id=candidate
        ).exists():
            resolved_cong_id = candidate
    elif not user.access_main_church:
        # Sem header: se o usuário só tem UMA Congregação vinculada, resolve
        # sozinho sem exigir que o frontend mande o header explicitamente.
        linked = list(
            UserCongregationAccess.objects.filter(user=user).values_list(
                "congregation_id", flat=True
            )
        )
        if len(linked) == 1:
            resolved_cong_id = linked[0]

    TenantContext.set_current_congregation_id(resolved_cong_id)
    TenantContext.set_main_church_access_denied(
        (not user.access_main_church) and resolved_cong_id is None
    )


class TenantAwareMixin:
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if request.user and request.user.is_authenticated:
            resolve_tenant_context(request, request.user)


class BaseAPIView(TenantAwareMixin, APIView):
    pass


class BaseGenericAPIView(TenantAwareMixin, GenericAPIView):
    pass


class BaseViewSet(TenantAwareMixin, GenericViewSet):
    pass
