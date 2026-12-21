from datetime import date

from apps.common.exceptions import ResourceNotFoundException
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from .services import get_org_settings, set_org_setting


def _parse_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _get_church_in_org(pk, organization_id):
    from apps.churches.models import Church

    try:
        return Church.objects.get(id=pk, organization_id=organization_id)
    except Church.DoesNotExist:
        raise ResourceNotFoundException("Church", pk)


class AdminStatsView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request):
        from apps.congregations.models import Congregation
        from apps.members.models import Member
        from apps.churches.models import Church
        from apps.users.models import User, UserRole

        organization_id = TenantContext.get_current_tenant()
        church_id = SecurityUtils.get_effective_church_id()

        churches_qs = Church.objects.filter(organization_id=organization_id)
        congregations_qs = Congregation.objects.filter(organization_id=organization_id)
        users_qs = User.objects.filter(organization_id=organization_id, deleted=False)
        members_qs = Member.objects.filter(organization_id=organization_id, deleted=False)
        if church_id is not None:
            churches_qs = churches_qs.filter(id=church_id)
            congregations_qs = congregations_qs.filter(church_id=church_id)
            users_qs = users_qs.filter(church_id=church_id)
            members_qs = members_qs.filter(church_id=church_id)

        role_rows = (
            UserRole.objects.filter(user__in=users_qs)
            .values("role__name")
            .order_by("role__name")
        )
        role_totals = {}
        for row in role_rows:
            role_totals[row["role__name"]] = role_totals.get(row["role__name"], 0) + 1
        users_by_role = [{"role": name, "total": total} for name, total in role_totals.items()]

        transactions_total, balance_reais = _finance_summary(organization_id, church_id)
        documents_total = _documents_count(organization_id, church_id)
        open_tickets = _open_support_tickets(organization_id, church_id)

        return api_success({
            "churches": churches_qs.count(),
            "congregations": congregations_qs.count(),
            "users": users_qs.count(),
            "usersByRole": users_by_role,
            "members": members_qs.count(),
            "transactions": transactions_total,
            "balance": balance_reais,
            "documents": documents_total,
            "supportTicketsOpen": open_tickets,
        })


def _finance_summary(organization_id, church_id):
    """Forward-reference: apps.finance ainda está em construção em
    paralelo. Assume FinancialTransaction(organization_id, church_id) e
    FinancialAccount(organization_id, church_id, balance_cents)."""
    try:
        from apps.finance.models import FinancialAccount, FinancialTransaction
    except ImportError:
        return 0, 0

    from django.db.models import Sum

    tx_qs = FinancialTransaction.objects.filter(organization_id=organization_id)
    acc_qs = FinancialAccount.objects.filter(organization_id=organization_id)
    if church_id is not None:
        tx_qs = tx_qs.filter(church_id=church_id)
        acc_qs = acc_qs.filter(church_id=church_id)
    balance_cents = acc_qs.aggregate(total=Sum("current_balance_cents"))["total"] or 0
    return tx_qs.count(), balance_cents / 100


def _documents_count(organization_id, church_id):
    """Forward-reference: apps.documents ainda está em construção.
    Assume Document(organization_id, church_id)."""
    try:
        from apps.documents.models import Document
    except ImportError:
        return 0

    qs = Document.objects.filter(organization_id=organization_id)
    if church_id is not None:
        qs = qs.filter(church_id=church_id)
    return qs.count()


def _open_support_tickets(organization_id, church_id):
    """Forward-reference: apps.support ainda está em construção. Assume
    SupportTicket(organization_id, church_id, status) com status 'OPEN'
    identificando tickets em aberto."""
    try:
        from apps.support.models import SupportTicket
    except ImportError:
        return 0

    qs = SupportTicket.objects.filter(organization_id=organization_id, status="OPEN")
    if church_id is not None:
        qs = qs.filter(church_id=church_id)
    return qs.count()


class AdminChurchesView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request):
        from apps.churches.models import Church
        from apps.congregations.models import Congregation
        from apps.members.models import Member
        from apps.users.models import User

        organization_id = TenantContext.get_current_tenant()
        qs = Church.objects.filter(organization_id=organization_id)

        name = request.query_params.get("name")
        if name:
            qs = qs.filter(name__icontains=name)
        city = request.query_params.get("city")
        if city:
            qs = qs.filter(city__icontains=city)
        state = request.query_params.get("state")
        if state:
            qs = qs.filter(state__iexact=state)
        status = request.query_params.get("status")
        if status:
            qs = qs.filter(status__iexact=status)
        plan_id = request.query_params.get("planId")
        if plan_id:
            qs = qs.filter(plan_id=plan_id)
        created_from = _parse_date(request.query_params.get("createdFrom"))
        if created_from:
            qs = qs.filter(created_at__date__gte=created_from)
        created_to = _parse_date(request.query_params.get("createdTo"))
        if created_to:
            qs = qs.filter(created_at__date__lte=created_to)

        data = []
        for church in qs.order_by("name"):
            data.append({
                "id": church.id,
                "name": church.name,
                "city": church.city,
                "state": church.state,
                "cnpj": church.cnpj,
                "status": church.status,
                "logo_url": church.logo_url,
                "created_at": church.created_at,
                "plan_name": church.plan.name if church.plan_id else None,
                "congregation_count": Congregation.objects.filter(church_id=church.id).count(),
                "user_count": User.objects.filter(church_id=church.id, deleted=False).count(),
                "member_count": Member.objects.filter(church_id=church.id, deleted=False).count(),
            })
        return api_success(data)


class AdminChurchCongregationsView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request, pk):
        from apps.congregations.models import Congregation
        from apps.members.models import Member
        from apps.users.models import User

        organization_id = TenantContext.get_current_tenant()
        _get_church_in_org(pk, organization_id)

        data = []
        for cong in Congregation.objects.filter(church_id=pk).order_by("name"):
            data.append({
                "id": cong.id,
                "name": cong.name,
                "city": cong.city,
                "state": cong.state,
                "status": cong.status,
                "user_count": User.objects.filter(congregation_id=cong.id, deleted=False).count(),
                "member_count": Member.objects.filter(congregation_id=cong.id, deleted=False).count(),
            })
        return api_success(data)


class AdminChurchUsersView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request, pk):
        from apps.users.models import User

        organization_id = TenantContext.get_current_tenant()
        _get_church_in_org(pk, organization_id)

        data = []
        for user in User.objects.filter(church_id=pk, deleted=False).order_by("name"):
            data.append({
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "active": user.active,
                "roles": ", ".join(user.role_names()),
                "created_at": user.created_at,
            })
        return api_success(data)


class AdminChurchStatsView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request, pk):
        from apps.congregations.models import Congregation
        from apps.members.models import Member
        from apps.users.models import User

        organization_id = TenantContext.get_current_tenant()
        _get_church_in_org(pk, organization_id)

        congregations_total = Congregation.objects.filter(church_id=pk).count()
        users_total = User.objects.filter(church_id=pk, deleted=False).count()
        members_total = Member.objects.filter(church_id=pk, deleted=False).count()
        active_members = Member.objects.filter(church_id=pk, deleted=False, status="ATIVO").count()
        documents_total = _documents_count(organization_id, pk)
        transactions_this_period = _transactions_this_period(organization_id, pk)
        consolidated_balance_cents = _consolidated_balance_cents(organization_id, pk)
        open_tickets = _open_support_tickets(organization_id, pk)

        return api_success({
            "congregations": congregations_total,
            "users": users_total,
            "members": members_total,
            "activeMembers": active_members,
            "documents": documents_total,
            "transactionsThisPeriod": transactions_this_period,
            "consolidatedBalanceCents": consolidated_balance_cents,
            "openSupportTickets": open_tickets,
        })


def _transactions_this_period(organization_id, church_id):
    try:
        from apps.finance.models import FinancialTransaction
    except ImportError:
        return 0

    today = date.today()
    start = today.replace(day=1)
    return FinancialTransaction.objects.filter(
        organization_id=organization_id, church_id=church_id,
        transaction_date__gte=start, transaction_date__lte=today,
    ).count()


def _consolidated_balance_cents(organization_id, church_id):
    try:
        from apps.finance.models import FinancialAccount
    except ImportError:
        return 0

    from django.db.models import Sum

    return FinancialAccount.objects.filter(
        organization_id=organization_id, church_id=church_id
    ).aggregate(total=Sum("current_balance_cents"))["total"] or 0


class AdminSettingsView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request):
        return api_success(get_org_settings(TenantContext.get_current_tenant()))


class AdminSettingUpdateView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def put(self, request, key):
        new_value = request.data.get("value")
        result = set_org_setting(TenantContext.get_current_tenant(), key, new_value)
        return api_success(result)
