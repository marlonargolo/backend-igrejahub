import secrets
import string

from django.contrib.auth.hashers import make_password
from django.db import transaction

from apps.audit.services import log_action
from apps.common.exceptions import BusinessException
from apps.common.security import SecurityUtils
from apps.roles.models import Role
from apps.users.models import User, UserChurchAccess

from .models import Church

_PASSWORD_ALPHABET = string.ascii_letters + string.digits + "#@$%&*"


def generate_secure_password(length=14):
    return "".join(secrets.choice(_PASSWORD_ALPHABET) for _ in range(length))


def deactivate_church(church):
    """DELETE /churches/{id} no frontend é um soft-delete: a Igreja some das
    listagens ativas, mas nunca é apagada de verdade (tem Congregações,
    Membros etc. dependentes)."""
    church.status = "INACTIVE"
    church.save(update_fields=["status"])
    log_action("DELETE_CHURCH", "CHURCH", church.id, {"status": "ACTIVE"}, {"status": "INACTIVE"})


def get_churches_queryset(user, organization_id):
    qs = Church.objects.filter(organization_id=organization_id)
    if SecurityUtils.can_view_all():
        return qs
    effective_church_id = SecurityUtils.get_effective_church_id()
    if effective_church_id is None:
        return qs.none()
    return qs.filter(id=effective_church_id)


@transaction.atomic
def create_church(organization_id, data):
    admin_email = data.get("adminEmail")
    if not admin_email:
        raise BusinessException("Informe o email do administrador da Igreja (adminEmail).")
    if User.objects.filter(email=admin_email).exists():
        raise BusinessException(f"Email já cadastrado: {admin_email}", code="EMAIL_ALREADY_EXISTS")

    plan_id = data.get("planId")
    if plan_id is not None:
        from apps.plans.models import Plan

        try:
            plan = Plan.objects.get(id=plan_id)
        except Plan.DoesNotExist:
            raise BusinessException(f"Plano não encontrado: {plan_id}", code="NOT_FOUND", status=404)
    else:
        plan = None

    church = Church.objects.create(
        organization_id=organization_id,
        name=data["name"],
        city=data.get("city"),
        state=data.get("state"),
        address=data.get("address"),
        zip_code=data.get("zipCode"),
        phone=data.get("phone"),
        email=data.get("email"),
        cnpj=data.get("cnpj"),
        plan=plan,
    )

    admin_name = data.get("adminName") or f"Administrador {church.name}"
    # Se o formulário já coletou a senha do administrador, usamos exatamente
    # essa (é o valor que a tela exibe de volta ao operador); só geramos uma
    # aleatória quando nenhuma foi informada.
    raw_password = data.get("adminPassword") or generate_secure_password()

    admin = User(
        name=admin_name,
        email=admin_email,
        organization_id=organization_id,
        church_id=church.id,
        active=True,
        verified=False,
        access_main_church=True,
    )
    admin.password = make_password(raw_password)
    admin.save()

    admin_role = Role.objects.filter(name="ADMIN").first()
    if admin_role:
        admin.roles.add(admin_role)

    UserChurchAccess.objects.get_or_create(user=admin, church_id=church.id)

    log_action("CREATE_CHURCH", "CHURCH", church.id, None, {"name": church.name, "adminEmail": admin_email})

    return church, admin_name, admin_email, raw_password
