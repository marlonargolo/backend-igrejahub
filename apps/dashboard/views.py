from datetime import date

from apps.common.responses import api_success
from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView


def _parse_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _resolve_scope(request):
    """Mesma regra usada no resto do sistema: o TenantContext sempre vence.
    Só ROOT em modo global (can_view_all) pode usar os query params
    churchId/congregationId do dashboard para recortar a visão — para
    qualquer outro chamador eles são ignorados (nunca alargam o escopo que
    o TenantContext já resolveu)."""
    organization_id = TenantContext.get_current_tenant()
    church_id = None
    congregation_id = None
    if SecurityUtils.can_view_all():
        church_id = _parse_int(request.query_params.get("churchId"))
        congregation_id = _parse_int(request.query_params.get("congregationId"))
    else:
        congregation_id = TenantContext.get_current_congregation_id()
        if congregation_id is None:
            church_id = SecurityUtils.get_effective_church_id()
    return organization_id, church_id, congregation_id


def _finance_totals(organization_id, church_id, congregation_id, start_date, end_date):
    """Depende de apps.finance. Nomes de campo conferidos contra o modelo
    real: FinancialAccount.current_balance_cents; FinancialTransaction.type
    ('REVENUE'/'EXPENSE'), .status ('PENDING'/'CONFIRMED'/'CANCELLED'),
    .amount_cents, .transaction_date. Import local para não quebrar o
    carregamento do app enquanto apps.finance ainda não existir."""
    from django.db.models import Sum

    try:
        from apps.finance.models import FinancialAccount, FinancialTransaction
    except ImportError:
        return {
            "monthlyRevenue": 0, "monthlyExpenses": 0, "balance": 0,
            "pendingTransactions": 0, "pendingRevenue": 0, "pendingExpenses": 0,
        }

    accounts_qs = FinancialAccount.objects.filter(organization_id=organization_id)
    transactions_qs = FinancialTransaction.objects.filter(organization_id=organization_id)
    if congregation_id is not None:
        accounts_qs = accounts_qs.filter(congregation_id=congregation_id)
        transactions_qs = transactions_qs.filter(congregation_id=congregation_id)
    elif church_id is not None:
        accounts_qs = accounts_qs.filter(church_id=church_id)
        transactions_qs = transactions_qs.filter(church_id=church_id)

    period_qs = transactions_qs.filter(
        status="CONFIRMED", transaction_date__gte=start_date, transaction_date__lte=end_date
    )
    pending_qs = transactions_qs.filter(status="PENDING")

    def _sum_cents(qs, type_):
        total = qs.filter(type=type_).aggregate(total=Sum("amount_cents"))["total"] or 0
        return total / 100

    return {
        "monthlyRevenue": _sum_cents(period_qs, "REVENUE"),
        "monthlyExpenses": _sum_cents(period_qs, "EXPENSE"),
        "balance": (accounts_qs.aggregate(total=Sum("current_balance_cents"))["total"] or 0) / 100,
        "pendingTransactions": pending_qs.count(),
        "pendingRevenue": _sum_cents(pending_qs, "REVENUE"),
        "pendingExpenses": _sum_cents(pending_qs, "EXPENSE"),
    }


class DashboardView(BaseAPIView):
    def get(self, request):
        from apps.assets.models import Asset
        from apps.churches.models import Church
        from apps.congregations.models import Congregation
        from apps.members.models import Member
        from apps.users.models import User

        organization_id, church_id, congregation_id = _resolve_scope(request)

        start_date = _parse_date(request.query_params.get("startDate")) or date.today().replace(day=1)
        end_date = _parse_date(request.query_params.get("endDate")) or date.today()

        members_qs = Member.objects.filter(organization_id=organization_id, deleted=False)
        churches_qs = Church.objects.filter(organization_id=organization_id)
        congregations_qs = Congregation.objects.filter(organization_id=organization_id)
        users_qs = User.objects.filter(organization_id=organization_id, active=True, deleted=False)
        assets_qs = Asset.objects.filter(organization_id=organization_id)

        if congregation_id is not None:
            members_qs = members_qs.filter(congregation_id=congregation_id)
            congregations_qs = congregations_qs.filter(id=congregation_id)
            users_qs = users_qs.filter(congregation_id=congregation_id)
            assets_qs = assets_qs.filter(congregation_id=congregation_id)
            congregation_church_id = congregations_qs.values_list("church_id", flat=True).first()
            churches_qs = (
                churches_qs.filter(id=congregation_church_id) if congregation_church_id else churches_qs.none()
            )
        elif church_id is not None:
            members_qs = members_qs.filter(church_id=church_id)
            churches_qs = churches_qs.filter(id=church_id)
            congregations_qs = congregations_qs.filter(church_id=church_id)
            users_qs = users_qs.filter(church_id=church_id)
            assets_qs = assets_qs.filter(church_id=church_id)

        totals = _finance_totals(organization_id, church_id, congregation_id, start_date, end_date)

        return api_success({
            "totalMembers": members_qs.count(),
            "totalChurches": churches_qs.count(),
            "totalCongregations": congregations_qs.count(),
            "monthlyRevenue": totals["monthlyRevenue"],
            "monthlyExpenses": totals["monthlyExpenses"],
            "balance": totals["balance"],
            "totalAssets": assets_qs.count(),
            "activeUsers": users_qs.count(),
            "pendingTransactions": totals["pendingTransactions"],
            "pendingRevenue": totals["pendingRevenue"],
            "pendingExpenses": totals["pendingExpenses"],
        })
