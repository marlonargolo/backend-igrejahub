"""
Monta o UserInfoDto equivalente — usado tanto por /auth/login quanto por
/auth/me. IMPORTANTE: no backend anterior, o /auth/login esqueceu de
preencher accessMainChurch/linkedCongregationIds/enabledModules (só /auth/me
preenchia) — bug real já corrigido lá nesta mesma sessão. Aqui usamos a
MESMA função para os dois endpoints desde o início, pra nunca divergir de
novo.
"""

from apps.modules.services import get_enabled_module_keys
from apps.organizations.models import Organization
from apps.users.services import get_own_linked_congregation_ids


def build_user_info(user):
    organization_name = (
        Organization.objects.filter(id=user.organization_id)
        .values_list("name", flat=True)
        .first()
    )
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "organizationId": user.organization_id,
        "organizationName": organization_name,
        "churchId": user.church_id,
        "congregationId": user.congregation_id,
        "accessMainChurch": user.access_main_church,
        # Sempre devolvido, independente de accessMainChurch: autorizar a
        # sede não concede entrada automática em todas as Congregações — o
        # front precisa saber exatamente quais foram vinculadas em qualquer
        # caso.
        "linkedCongregationIds": get_own_linked_congregation_ids(user.id),
        "enabledModules": get_enabled_module_keys(user.church_id),
        "roles": user.role_names(),
        "permissions": sorted(user.permission_names()),
    }
