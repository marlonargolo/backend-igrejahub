from django.contrib.auth.hashers import make_password
from django.db import transaction

from apps.audit.services import log_action
from apps.common.exceptions import BusinessException, ResourceNotFoundException
from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext
from apps.congregations.models import Congregation
from apps.roles.models import Role

from .models import User, UserChurchAccess, UserCongregationAccess, UserPermission

BLOCKED_INDIVIDUAL = {"ROOT_ACCESS", "BILLING_MANAGE", "BILLING_VIEW", "ACCOUNTING_ADMIN", "AUDIT_VIEW"}


def get_own_linked_congregation_ids(user_id):
    """Sem checagem de escopo — usado só por /auth/me e /auth/login, para o
    próprio usuário saber suas congregações vinculadas."""
    return list(
        UserCongregationAccess.objects.filter(user_id=user_id).values_list(
            "congregation_id", flat=True
        )
    )


def get_users_queryset(organization_id):
    qs = User.objects.filter(organization_id=organization_id, deleted=False)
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


def get_manageable_user(pk, organization_id):
    try:
        return get_users_queryset(organization_id).get(id=pk)
    except User.DoesNotExist:
        raise ResourceNotFoundException("User", pk)


def assign_role(user, role_ids=None, role_name=None):
    if role_ids:
        user.roles.set(Role.objects.filter(id__in=role_ids))
    elif role_name:
        role = Role.objects.filter(name=role_name).first()
        if role:
            user.roles.set([role])


@transaction.atomic
def create_user(organization_id, data):
    if User.objects.filter(email=data["email"]).exists():
        raise BusinessException(f"Email já cadastrado: {data['email']}")

    if SecurityUtils.can_view_all():
        raise BusinessException("Selecione uma Igreja para criar o usuário.")

    target_church_id = SecurityUtils.get_effective_church_id()
    if target_church_id is None:
        raise BusinessException("Seu usuário não está vinculado a nenhuma Igreja.")

    caller_cong_id = TenantContext.get_current_congregation_id()
    if caller_cong_id is not None:
        target_cong_id = caller_cong_id
    else:
        if TenantContext.is_main_church_access_denied():
            raise BusinessException("Selecione uma Congregação para continuar.")
        target_cong_id = data.get("congregationId")
        if target_cong_id is not None and not Congregation.objects.filter(
            organization_id=organization_id, id=target_cong_id, church_id=target_church_id
        ).exists():
            raise BusinessException("Você só pode vincular o usuário a uma congregação da sua própria Igreja.")

    user = User(
        name=data["name"], email=data["email"], phone=data.get("phone"),
        organization_id=organization_id, church_id=target_church_id, congregation_id=target_cong_id,
        active=data.get("active") if data.get("active") is not None else True,
        verified=False, access_main_church=True,
    )
    user.password = make_password(data["password"])
    user.save()

    assign_role(user, data.get("roleIds"), data.get("roleName"))

    UserChurchAccess.objects.get_or_create(user=user, church_id=target_church_id)
    if target_cong_id is not None:
        UserCongregationAccess.objects.get_or_create(user=user, congregation_id=target_cong_id)

    log_action(
        "CREATE_USER", "USER", user.id, None,
        {"email": user.email, "churchId": target_church_id, "congregationId": target_cong_id},
    )
    return user


def set_user_congregations(user, congregation_ids):
    UserCongregationAccess.objects.filter(user=user).delete()
    UserCongregationAccess.objects.bulk_create(
        [UserCongregationAccess(user=user, congregation_id=cid) for cid in congregation_ids]
    )
    log_action("SET_USER_CONGREGATIONS", "USER", user.id, None, {"congregationIds": congregation_ids})


def transfer_user_church(user, new_church_id):
    old_church_id = user.church_id
    user.church_id = new_church_id
    user.congregation_id = None
    user.save(update_fields=["church_id", "congregation_id"])
    UserChurchAccess.objects.get_or_create(user=user, church_id=new_church_id)
    UserCongregationAccess.objects.filter(user=user).delete()
    log_action("SET_USER_CHURCHES", "USER", user.id, {"churchId": old_church_id}, {"churchId": new_church_id})


def set_access_main_church(user, value):
    user.access_main_church = value
    user.save(update_fields=["access_main_church"])
    log_action("SET_USER_ACCESS_MAIN_CHURCH", "USER", user.id, None, {"accessMainChurch": value})


def get_available_permissions(caller):
    from apps.permissions.models import Permission

    is_root = caller.has_permission("ROOT_ACCESS")
    qs = Permission.objects.filter(active=True)
    if not is_root:
        qs = qs.exclude(name__in=BLOCKED_INDIVIDUAL).exclude(category__in=["SYSTEM", "BILLING"])
    return qs.order_by("category", "name")


def get_user_permissions(user):
    return list(
        UserPermission.objects.filter(user=user, permission__active=True).values_list(
            "permission__name", flat=True
        )
    )


def set_user_permissions(user, names, granted_by):
    from apps.permissions.models import Permission

    UserPermission.objects.filter(user=user).delete()
    permissions = Permission.objects.filter(name__in=names)
    UserPermission.objects.bulk_create(
        [UserPermission(user=user, permission=p) for p in permissions]
    )


def reset_user_password(user):
    from apps.churches.services import generate_secure_password

    raw_password = generate_secure_password()
    user.password = make_password(raw_password)
    user.save(update_fields=["password"])
    log_action("RESET_USER_PASSWORD", "USER", user.id, None, {})
    return raw_password
