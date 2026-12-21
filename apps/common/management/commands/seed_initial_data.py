"""
Seed inicial equivalente às migrations V4/V22/V26/V29/V30/V36/V38/V49/V51
do backend anterior: permissões completas, roles com seus vínculos de
permissão, usuário ROOT, catálogo de módulos, planos.

Idempotente — pode rodar de novo sem duplicar nada (usa get_or_create).

Uso: python manage.py seed_initial_data
"""

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.modules.models import Module
from apps.organizations.models import Organization
from apps.permissions.models import Permission
from apps.plans.models import Plan
from apps.roles.models import Role
from apps.users.models import User

PERMISSIONS = {
    "MEMBERS": ["MEMBER_VIEW", "MEMBER_CREATE", "MEMBER_UPDATE", "MEMBER_DELETE"],
    "FINANCE": [
        "FINANCE_VIEW", "FINANCE_CREATE", "FINANCE_UPDATE", "FINANCE_CONFIRM",
        "FINANCE_CANCEL", "FINANCE_EXPORT",
    ],
    "ACCOUNTING": [
        "ACCOUNTING_VIEW", "ACCOUNTING_CREATE", "ACCOUNTING_UPDATE",
        "ACCOUNTING_EXPORT", "ACCOUNTING_REPORT", "ACCOUNTING_ADMIN",
    ],
    "ASSETS": ["ASSET_VIEW", "ASSET_CREATE", "ASSET_UPDATE", "ASSET_DELETE"],
    "REPORTS": ["REPORT_VIEW", "REPORT_CREATE", "REPORT_DOWNLOAD", "REPORT_VIEW_ALL"],
    "USERS": [
        "USER_VIEW", "USER_CREATE", "USER_UPDATE", "USER_DISABLE",
        "USER_ROLE_MANAGE", "USER_CHURCH_TRANSFER",
    ],
    "AUDIT": ["AUDIT_VIEW"],
    "SETTINGS": ["SETTINGS_VIEW", "SETTINGS_UPDATE"],
    "BILLING": ["BILLING_VIEW", "BILLING_MANAGE"],
    "SYSTEM": ["ROOT_ACCESS", "CHURCH_VIEW_ALL"],
    "CHURCH": ["CONGREGATION_MANAGE"],
    "SUPPORT": ["SUPPORT_VIEW", "SUPPORT_CREATE", "SUPPORT_UPDATE", "SUPPORT_MANAGE"],
    "ADMIN": ["ADMIN_EXTERNAL_ACCESS"],
}

ALL_PERMISSION_NAMES = [name for names in PERMISSIONS.values() for name in names]

# ADMIN tem tudo, exceto estes — mesma exceção do backend anterior
# (V22/V29/V30: concessão em massa menos ROOT_ACCESS, mais os que vieram
# depois e nunca foram liberados pra ADMIN: CHURCH_VIEW_ALL, SUPPORT_MANAGE,
# REPORT_VIEW_ALL, ADMIN_EXTERNAL_ACCESS).
ADMIN_EXCLUDED = {"ROOT_ACCESS", "CHURCH_VIEW_ALL", "SUPPORT_MANAGE", "REPORT_VIEW_ALL", "ADMIN_EXTERNAL_ACCESS"}

ROLE_GRANTS = {
    "ROOT": ALL_PERMISSION_NAMES,
    "ADMIN": [p for p in ALL_PERMISSION_NAMES if p not in ADMIN_EXCLUDED],
    "PASTOR_PRINCIPAL": [
        "MEMBER_VIEW", "MEMBER_CREATE", "MEMBER_UPDATE", "FINANCE_VIEW", "FINANCE_CONFIRM",
        "ACCOUNTING_VIEW", "ACCOUNTING_REPORT", "ASSET_VIEW", "REPORT_VIEW", "REPORT_CREATE",
        "REPORT_DOWNLOAD", "USER_VIEW", "SETTINGS_VIEW",
    ],
    "PASTOR_CONGREGACAO": [
        "MEMBER_VIEW", "MEMBER_CREATE", "MEMBER_UPDATE", "FINANCE_VIEW", "ASSET_VIEW",
        "REPORT_VIEW", "REPORT_DOWNLOAD", "SETTINGS_VIEW",
    ],
    "TESOUREIRO": [
        "MEMBER_VIEW", "FINANCE_VIEW", "FINANCE_CREATE", "FINANCE_UPDATE", "FINANCE_CONFIRM",
        "FINANCE_CANCEL", "FINANCE_EXPORT", "ACCOUNTING_VIEW", "ACCOUNTING_CREATE",
        "ACCOUNTING_UPDATE", "ACCOUNTING_EXPORT", "ACCOUNTING_REPORT", "ASSET_VIEW",
        "REPORT_VIEW", "REPORT_DOWNLOAD", "SETTINGS_VIEW",
    ],
    "SECRETARIO": [
        "MEMBER_VIEW", "MEMBER_CREATE", "MEMBER_UPDATE", "MEMBER_DELETE", "REPORT_VIEW",
        "REPORT_CREATE", "REPORT_DOWNLOAD", "SETTINGS_VIEW", "SETTINGS_UPDATE",
    ],
    "USUARIO": ["MEMBER_VIEW", "FINANCE_VIEW", "ASSET_VIEW", "REPORT_VIEW", "SETTINGS_VIEW"],
    "CONTADOR": [
        "ACCOUNTING_VIEW", "ACCOUNTING_CREATE", "ACCOUNTING_UPDATE", "ACCOUNTING_EXPORT",
        "ACCOUNTING_REPORT", "ACCOUNTING_ADMIN", "MEMBER_VIEW", "FINANCE_VIEW",
        "FINANCE_CREATE", "FINANCE_UPDATE", "FINANCE_CONFIRM", "FINANCE_CANCEL", "FINANCE_EXPORT",
    ],
}

PLANS = [
    {
        "name": "BASICO", "price": 79.00, "max_users": 3, "max_congregations": 1, "max_members": 100,
        "features": '["Membros","Relatórios básicos"]',
    },
    {
        "name": "PROFISSIONAL", "price": 149.00, "max_users": 10, "max_congregations": 5, "max_members": 500,
        "features": '["Membros","Tesouraria","Patrimônio","Relatórios avançados"]',
    },
    {
        "name": "PREMIUM", "price": 299.00, "max_users": 999, "max_congregations": 999, "max_members": 9999,
        "features": '["Membros","Tesouraria","Patrimônio","Contabilidade","Multi-congregações"]',
    },
]

MODULES = [
    ("SECRETARIA", "Secretaria", "Gestão de membros, documentos e transferências"),
    ("TESOURARIA", "Tesouraria", "Contas, transações e transferências financeiras"),
    ("PATRIMONIO", "Patrimônio", "Cadastro e movimentação de bens"),
    ("CONTABILIDADE", "Contabilidade", "Fechamento mensal, exportação e demonstrações contábeis"),
    ("SUPORTE", "Suporte", "Chamados e atendimento"),
]


class Command(BaseCommand):
    help = "Popula permissões, roles, planos, módulos e o usuário ROOT inicial."

    @transaction.atomic
    def handle(self, *args, **options):
        self._seed_permissions()
        roles_by_name = self._seed_roles_and_grants()
        self._seed_plans()
        self._seed_modules()
        self._seed_root(roles_by_name["ROOT"])
        self.stdout.write(self.style.SUCCESS("Seed inicial concluído."))

    def _seed_permissions(self):
        for category, names in PERMISSIONS.items():
            for name in names:
                Permission.objects.get_or_create(
                    name=name, defaults={"category": category, "active": True, "system": True}
                )
        self.stdout.write(f"  {len(ALL_PERMISSION_NAMES)} permissões garantidas.")

    def _seed_roles_and_grants(self):
        roles_by_name = {}
        for role_name, perm_names in ROLE_GRANTS.items():
            role, _ = Role.objects.get_or_create(
                name=role_name, defaults={"active": True, "system": True}
            )
            perms = Permission.objects.filter(name__in=perm_names)
            role.permissions.set(perms)
            roles_by_name[role_name] = role
        self.stdout.write(f"  {len(ROLE_GRANTS)} roles garantidas com suas permissões.")
        return roles_by_name

    def _seed_plans(self):
        for plan_data in PLANS:
            Plan.objects.get_or_create(
                name=plan_data["name"],
                defaults={
                    "organization_id": 1,
                    "price": plan_data["price"],
                    "max_users": plan_data["max_users"],
                    "max_congregations": plan_data["max_congregations"],
                    "max_members": plan_data["max_members"],
                    "features": plan_data["features"],
                    "active": True,
                    "system": True,
                },
            )
        self.stdout.write(f"  {len(PLANS)} planos garantidos.")

    def _seed_modules(self):
        for key, name, description in MODULES:
            Module.objects.get_or_create(
                key=key, defaults={"name": name, "description": description, "active": True}
            )
        self.stdout.write(f"  {len(MODULES)} módulos garantidos.")

    def _seed_root(self, root_role):
        org, _ = Organization.objects.get_or_create(
            name="IgrejaHub Root", defaults={"email": settings.ROOT_EMAIL, "plan": "ROOT", "active": True}
        )

        user, created = User.objects.get_or_create(
            email=settings.ROOT_EMAIL,
            defaults={
                "name": "Administrador Root",
                "organization_id": org.id,
                "church_id": None,
                "active": True,
                "verified": True,
                "access_main_church": True,
                "password": make_password(settings.ROOT_PASSWORD),
            },
        )
        if created:
            user.roles.add(root_role)
            self.stdout.write(self.style.SUCCESS(f"  Usuário ROOT criado: {settings.ROOT_EMAIL}"))
        else:
            self.stdout.write(f"  Usuário ROOT já existia: {settings.ROOT_EMAIL}")
