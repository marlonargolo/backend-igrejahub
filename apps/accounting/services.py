import csv
import io

from django.db import transaction
from django.db.models import Sum

from apps.audit.services import log_action
from apps.common.exceptions import BusinessException, ResourceNotFoundException
from apps.common.tenant import TenantContext

from .models import AccountingObservation, AccountingPeriod, ChartOfAccount, JournalEntry, JournalEntryLine


# ---------------------------------------------------------------------------
# Chart of accounts
# ---------------------------------------------------------------------------

def get_chart_of_accounts_queryset(organization_id):
    return ChartOfAccount.objects.filter(organization_id=organization_id)


def _compute_level(parent):
    return 1 if parent is None else parent.level + 1


def create_chart_of_account(organization_id, data):
    parent = None
    parent_id = data.get("parentId")
    if parent_id is not None:
        try:
            parent = ChartOfAccount.objects.get(organization_id=organization_id, id=parent_id)
        except ChartOfAccount.DoesNotExist:
            raise ResourceNotFoundException("ChartOfAccount", parent_id)

    account = ChartOfAccount.objects.create(
        organization_id=organization_id,
        code=data["code"],
        name=data["name"],
        account_type=data["accountType"],
        parent=parent,
        level=_compute_level(parent),
        normal_balance=data["normalBalance"],
        analytical=data.get("analytical", True),
        active=data.get("active", True),
    )
    log_action("CREATE_CHART_OF_ACCOUNT", "CHART_OF_ACCOUNT", account.id, None, {"code": account.code})
    return account


def update_chart_of_account(account, data):
    old_values = {"code": account.code, "name": account.name, "active": account.active}

    if "parentId" in data:
        parent_id = data["parentId"]
        if parent_id is None:
            account.parent = None
        else:
            if parent_id == account.id:
                raise BusinessException("Uma conta não pode ser sua própria conta-pai")
            try:
                account.parent = ChartOfAccount.objects.get(organization_id=account.organization_id, id=parent_id)
            except ChartOfAccount.DoesNotExist:
                raise ResourceNotFoundException("ChartOfAccount", parent_id)
        account.level = _compute_level(account.parent)

    field_map = {
        "code": "code", "name": "name", "accountType": "account_type",
        "normalBalance": "normal_balance", "analytical": "analytical", "active": "active",
    }
    for field, attr in field_map.items():
        if field in data:
            setattr(account, attr, data[field])

    account.save()
    log_action("UPDATE_CHART_OF_ACCOUNT", "CHART_OF_ACCOUNT", account.id, old_values, {"code": account.code, "name": account.name, "active": account.active})
    return account


def delete_chart_of_account(account):
    if ChartOfAccount.objects.filter(parent_id=account.id).exists():
        raise BusinessException("Não é possível excluir uma conta que possui subcontas")
    account.active = False
    account.save(update_fields=["active"])
    log_action("DELETE_CHART_OF_ACCOUNT", "CHART_OF_ACCOUNT", account.id, {"active": True}, {"active": False})
    return account


# ---------------------------------------------------------------------------
# Accounting periods
# ---------------------------------------------------------------------------

def get_periods_queryset(organization_id):
    return AccountingPeriod.objects.filter(organization_id=organization_id)


def has_open_period_for_date(organization_id, entry_date):
    return AccountingPeriod.objects.filter(
        organization_id=organization_id, status="OPEN", start_date__lte=entry_date, end_date__gte=entry_date
    ).exists()


def create_period(organization_id, data):
    period = AccountingPeriod.objects.create(
        organization_id=organization_id,
        name=data["name"],
        start_date=data["startDate"],
        end_date=data["endDate"],
    )
    log_action("CREATE_ACCOUNTING_PERIOD", "ACCOUNTING_PERIOD", period.id, None, {"name": period.name})
    return period


def close_period(period):
    if period.status == "CLOSED":
        raise BusinessException("Este período já está fechado")
    period.status = "CLOSED"
    period.save(update_fields=["status"])
    log_action("CLOSE_ACCOUNTING_PERIOD", "ACCOUNTING_PERIOD", period.id, {"status": "OPEN"}, {"status": "CLOSED"})
    return period


def reopen_period(period):
    if period.status == "OPEN":
        raise BusinessException("Este período já está aberto")
    period.status = "OPEN"
    period.save(update_fields=["status"])
    log_action("REOPEN_ACCOUNTING_PERIOD", "ACCOUNTING_PERIOD", period.id, {"status": "CLOSED"}, {"status": "OPEN"})
    return period


# ---------------------------------------------------------------------------
# Journal entries
# ---------------------------------------------------------------------------

def get_journal_entries_queryset(organization_id):
    return JournalEntry.objects.filter(organization_id=organization_id).prefetch_related("lines")


def _generate_entry_number(organization_id, entry_date):
    """Gera o número sequencial "{yyyyMM}-{00001}" por organização/mês.

    Usa select_for_update() sobre as linhas já existentes do mês (em vez de
    aplicá-lo direto sobre um count()/aggregate, que o Postgres recusa com
    "FOR UPDATE is not allowed with aggregate functions") para serializar
    lançamentos concorrentes do mesmo período e evitar números duplicados.
    """
    prefix = entry_date.strftime("%Y%m")
    existing_ids = list(
        JournalEntry.objects.select_for_update()
        .filter(organization_id=organization_id, entry_number__startswith=f"{prefix}-")
        .values_list("id", flat=True)
    )
    sequence = len(existing_ids) + 1
    return f"{prefix}-{sequence:05d}"


def create_journal_entry(organization_id, data):
    entry_date = data["entryDate"]
    lines_data = data["lines"]

    total_debit = sum(line.get("debitCents", 0) for line in lines_data)
    total_credit = sum(line.get("creditCents", 0) for line in lines_data)
    if total_debit != total_credit:
        raise BusinessException(
            f"O lançamento não está balanceado: débito {total_debit} ≠ crédito {total_credit}"
        )

    if not has_open_period_for_date(organization_id, entry_date):
        raise BusinessException(f"Não há período contábil aberto para a data {entry_date}")

    account_ids = {line["accountId"] for line in lines_data}
    found_accounts = set(
        ChartOfAccount.objects.filter(organization_id=organization_id, id__in=account_ids).values_list("id", flat=True)
    )
    missing = account_ids - found_accounts
    if missing:
        raise ResourceNotFoundException("ChartOfAccount", next(iter(missing)))

    with transaction.atomic():
        entry_number = _generate_entry_number(organization_id, entry_date)
        entry = JournalEntry.objects.create(
            organization_id=organization_id,
            entry_number=entry_number,
            entry_date=entry_date,
            description=data.get("description"),
            reference=data.get("reference"),
            status="DRAFT",
        )
        JournalEntryLine.objects.bulk_create([
            JournalEntryLine(
                journal_entry=entry,
                account_id=line["accountId"],
                debit_cents=line.get("debitCents", 0),
                credit_cents=line.get("creditCents", 0),
                description=line.get("description"),
            )
            for line in lines_data
        ])

    log_action("CREATE_JOURNAL_ENTRY", "JOURNAL_ENTRY", entry.id, None, {"entryNumber": entry.entry_number})
    return entry


def post_journal_entry(entry):
    if entry.status != "DRAFT":
        raise BusinessException(f"Só é possível contabilizar lançamentos em rascunho (status atual: {entry.status})")
    entry.status = "POSTED"
    entry.save(update_fields=["status"])
    log_action("POST_JOURNAL_ENTRY", "JOURNAL_ENTRY", entry.id, {"status": "DRAFT"}, {"status": "POSTED"})
    return entry


def cancel_journal_entry(entry, reason=None):
    if entry.status == "CANCELLED":
        raise BusinessException("Este lançamento já está cancelado")
    old_status = entry.status
    entry.status = "CANCELLED"
    entry.save(update_fields=["status"])
    log_action(
        "CANCEL_JOURNAL_ENTRY", "JOURNAL_ENTRY", entry.id,
        {"status": old_status}, {"status": "CANCELLED", "reason": reason},
    )
    return entry


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

def get_trial_balance(organization_id, as_of_date):
    """Saldo acumulado de todas as contas (lançamentos POSTED) desde o
    início até `as_of_date` (contrato real do frontend: um único parâmetro
    `date`, não um intervalo) — formato exigido por
    accounting.service.ts::TrialBalanceEntry."""
    qs = (
        JournalEntryLine.objects.filter(
            journal_entry__organization_id=organization_id,
            journal_entry__status="POSTED",
            journal_entry__entry_date__lte=as_of_date,
        )
        .values("account_id", "account__code", "account__name")
        .annotate(total_debit=Sum("debit_cents"), total_credit=Sum("credit_cents"))
        .order_by("account__code")
    )
    return [
        {
            "accountId": row["account_id"],
            "accountCode": row["account__code"],
            "accountName": row["account__name"],
            "debitCents": row["total_debit"] or 0,
            "creditCents": row["total_credit"] or 0,
            "balanceCents": (row["total_debit"] or 0) - (row["total_credit"] or 0),
        }
        for row in qs
    ]


def _account_balances(organization_id, account_types, date_filter):
    """Soma debit/credit por conta (lançamentos POSTED) e devolve o saldo já
    ajustado pelo normal_balance da conta (positivo = saldo "normal" da
    conta), diferente do trial balance que é cru (débito - crédito)."""
    qs = (
        JournalEntryLine.objects.filter(
            journal_entry__organization_id=organization_id,
            journal_entry__status="POSTED",
            account__account_type__in=account_types,
            **date_filter,
        )
        .values("account_id", "account__code", "account__name", "account__normal_balance")
        .annotate(total_debit=Sum("debit_cents"), total_credit=Sum("credit_cents"))
        .order_by("account__code")
    )
    results = []
    for row in qs:
        raw = (row["total_debit"] or 0) - (row["total_credit"] or 0)
        amount = raw if row["account__normal_balance"] == "DEBIT" else -raw
        results.append({
            "accountId": row["account_id"],
            "accountCode": row["account__code"],
            "accountName": row["account__name"],
            "amountCents": amount,
            "balanceCents": amount,
        })
    return results


def get_income_statement(organization_id, date_from, date_to):
    """Formato exigido por accounting.service.ts::IncomeStatement (apenas
    totais, snake_case)."""
    date_filter = {
        "journal_entry__entry_date__gte": date_from,
        "journal_entry__entry_date__lte": date_to,
    }
    revenues = _account_balances(organization_id, ["REVENUE"], date_filter)
    expenses = _account_balances(organization_id, ["EXPENSE"], date_filter)
    total_revenue = sum(r["amountCents"] for r in revenues)
    total_expense = sum(e["amountCents"] for e in expenses)
    return {
        "revenue_cents": total_revenue,
        "expense_cents": total_expense,
        "result_cents": total_revenue - total_expense,
    }


def get_balance_sheet(organization_id, as_of_date):
    """Formato exigido por accounting.service.ts::BalanceSheet (apenas
    totais, snake_case)."""
    date_filter = {"journal_entry__entry_date__lte": as_of_date}
    assets = _account_balances(organization_id, ["ASSET"], date_filter)
    liabilities = _account_balances(organization_id, ["LIABILITY"], date_filter)
    equity = _account_balances(organization_id, ["EQUITY"], date_filter)
    total_assets = sum(a["amountCents"] for a in assets)
    total_liabilities = sum(l["amountCents"] for l in liabilities)
    total_equity = sum(e["amountCents"] for e in equity)
    return {
        "assets_cents": total_assets,
        "liabilities_cents": total_liabilities,
        "equity_cents": total_equity,
    }


def get_overview(organization_id):
    accounts_qs = ChartOfAccount.objects.filter(organization_id=organization_id, active=True)
    periods_qs = AccountingPeriod.objects.filter(organization_id=organization_id)
    entries_qs = JournalEntry.objects.filter(organization_id=organization_id)

    from django.utils import timezone

    today = timezone.localdate()
    trial_balance = get_trial_balance(organization_id, today)
    trial_balance_total = sum(row["balanceCents"] for row in trial_balance)

    return {
        "chartOfAccountsCount": accounts_qs.count(),
        "openPeriodsCount": periods_qs.filter(status="OPEN").count(),
        "closedPeriodsCount": periods_qs.filter(status="CLOSED").count(),
        "draftEntriesCount": entries_qs.filter(status="DRAFT").count(),
        "postedEntriesCount": entries_qs.filter(status="POSTED").count(),
        "cancelledEntriesCount": entries_qs.filter(status="CANCELLED").count(),
        "currentMonthTrialBalanceCents": trial_balance_total,
    }


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

def export_journal_entries_csv(organization_id, start_date=None, end_date=None):
    qs = get_journal_entries_queryset(organization_id)
    if start_date:
        qs = qs.filter(entry_date__gte=start_date)
    if end_date:
        qs = qs.filter(entry_date__lte=end_date)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Número", "Data", "Descrição", "Referência", "Status", "Conta", "Débito (centavos)", "Crédito (centavos)"])
    for entry in qs.order_by("entry_date", "entry_number"):
        for line in entry.lines.all():
            writer.writerow([
                entry.entry_number, entry.entry_date, entry.description or "", entry.reference or "",
                entry.status, line.account_id, line.debit_cents, line.credit_cents,
            ])
    return buffer.getvalue()


# ---------------------------------------------------------------------------
# Observations
# ---------------------------------------------------------------------------

def get_observations(organization_id, transaction_id):
    return AccountingObservation.objects.filter(organization_id=organization_id, transaction_id=transaction_id)


def create_observation(organization_id, transaction_id, observation_text):
    observation = AccountingObservation.objects.create(
        organization_id=organization_id,
        transaction_id=transaction_id,
        observation=observation_text,
        created_by=TenantContext.get_current_user_id(),
    )
    log_action("CREATE_ACCOUNTING_OBSERVATION", "ACCOUNTING_OBSERVATION", observation.id, None, {"transactionId": transaction_id})
    return observation


def update_observation(observation, observation_text):
    old_value = observation.observation
    observation.observation = observation_text
    observation.save(update_fields=["observation", "updated_at"])
    log_action("UPDATE_ACCOUNTING_OBSERVATION", "ACCOUNTING_OBSERVATION", observation.id, {"observation": old_value}, {"observation": observation_text})
    return observation


def delete_observation(observation):
    log_action("DELETE_ACCOUNTING_OBSERVATION", "ACCOUNTING_OBSERVATION", observation.id, {"observation": observation.observation}, None)
    observation.delete()


# ---------------------------------------------------------------------------
# Reconciliation (financial_transactions pertence ao app finance, outro
# engenheiro está construindo em paralelo — import tardio de propósito:
# se o model/campos ainda não existirem, só falha quando este endpoint for
# chamado, nunca no carregamento do app nem em manage.py check/makemigrations).
# ---------------------------------------------------------------------------

def _get_financial_transaction(organization_id, pk):
    from apps.finance.models import FinancialTransaction

    try:
        return FinancialTransaction.objects.get(organization_id=organization_id, id=pk)
    except FinancialTransaction.DoesNotExist:
        raise ResourceNotFoundException("FinancialTransaction", pk)
    except AttributeError:
        raise BusinessException(
            "Modelo financeiro ainda não possui o manager padrão esperado",
            code="INTEGRATION_ERROR", status=500,
        )


def reconcile_transaction(organization_id, pk):
    transaction_obj = _get_financial_transaction(organization_id, pk)
    if getattr(transaction_obj, "reconciled", False):
        raise BusinessException("Esta transação já está conciliada")

    from django.utils import timezone

    transaction_obj.reconciled = True
    transaction_obj.reconciled_at = timezone.now()
    transaction_obj.reconciled_by = TenantContext.get_current_user_id()
    transaction_obj.save(update_fields=["reconciled", "reconciled_at", "reconciled_by"])
    log_action("RECONCILE_TRANSACTION", "FINANCIAL_TRANSACTION", transaction_obj.id, {"reconciled": False}, {"reconciled": True})
    return transaction_obj


def unreconcile_transaction(organization_id, pk):
    transaction_obj = _get_financial_transaction(organization_id, pk)
    if not getattr(transaction_obj, "reconciled", False):
        raise BusinessException("Esta transação ainda não está conciliada")

    transaction_obj.reconciled = False
    transaction_obj.reconciled_at = None
    transaction_obj.reconciled_by = None
    transaction_obj.save(update_fields=["reconciled", "reconciled_at", "reconciled_by"])
    log_action("UNRECONCILE_TRANSACTION", "FINANCIAL_TRANSACTION", transaction_obj.id, {"reconciled": True}, {"reconciled": False})
    return transaction_obj
