from decimal import ROUND_HALF_UP, Decimal

from django.core.files.storage import default_storage
from django.core.paginator import EmptyPage, Paginator
from django.db.models import F, Q, Sum
from django.utils import timezone

from apps.audit.services import log_action
from apps.common.exceptions import BusinessException, ResourceNotFoundException
from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext

from .models import FinancialAccount, FinancialCategory, FinancialTransaction, FinancialTransfer


# --- Dinheiro: inteiro em centavos no banco, Decimal/float só na borda ----

def cents_to_reais(cents):
    if cents is None:
        return None
    return float(Decimal(cents) / 100)


def reais_to_cents(value):
    if value is None:
        return None
    return int(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100)


def check_permission(request, perm):
    if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission(perm)):
        raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


# --- Paginação no formato bruto do Spring Page (contas e transações) ------

def paginate_page(request, queryset, serializer_class, context=None, default_size=20, max_size=200):
    try:
        page_param = int(request.query_params.get("page", 0) or 0)
    except (TypeError, ValueError):
        page_param = 0
    try:
        size = int(request.query_params.get("size", default_size) or default_size)
    except (TypeError, ValueError):
        size = default_size
    size = max(1, min(size, max_size))
    page_param = max(0, page_param)

    paginator = Paginator(queryset, size)
    total = paginator.count
    total_pages = paginator.num_pages if total > 0 else 0

    try:
        page_obj = paginator.page(page_param + 1) if total > 0 else None
        items = list(page_obj.object_list) if page_obj else []
    except EmptyPage:
        items = []

    number_of_elements = len(items)
    sort_meta = {"empty": True, "sorted": False, "unsorted": True}
    serializer = serializer_class(items, many=True, context=context or {})

    return {
        "content": serializer.data,
        "pageable": {
            "pageNumber": page_param,
            "pageSize": size,
            "sort": sort_meta,
            "offset": page_param * size,
            "paged": True,
            "unpaged": False,
        },
        "totalElements": total,
        "totalPages": total_pages,
        "last": total == 0 or (page_param + 1) >= total_pages,
        "size": size,
        "number": page_param,
        "sort": sort_meta,
        "numberOfElements": number_of_elements,
        "first": page_param == 0,
        "empty": number_of_elements == 0,
    }


# --- Escopo por tenant, igual ao padrão de apps/members/services.py -------

def _scope_by_church_and_congregation(qs, church_field="church_id", congregation_field="congregation_id"):
    if SecurityUtils.can_view_all():
        return qs

    congregation_id = TenantContext.get_current_congregation_id()
    if congregation_id is not None:
        return qs.filter(**{congregation_field: congregation_id})

    if TenantContext.is_main_church_access_denied():
        return qs.none()

    church_id = SecurityUtils.get_effective_church_id()
    if church_id is None:
        return qs.none()
    return qs.filter(**{church_field: church_id})


def get_accounts_queryset(organization_id):
    qs = FinancialAccount.objects.filter(organization_id=organization_id)
    return _scope_by_church_and_congregation(qs)


def get_transactions_queryset(organization_id):
    qs = FinancialTransaction.objects.filter(organization_id=organization_id)
    return _scope_by_church_and_congregation(qs)


def get_transfers_queryset(organization_id):
    qs = FinancialTransfer.objects.filter(organization_id=organization_id)
    if SecurityUtils.can_view_all():
        return qs

    congregation_id = TenantContext.get_current_congregation_id()
    if congregation_id is not None:
        account_ids = list(
            FinancialAccount.objects.filter(
                organization_id=organization_id, congregation_id=congregation_id
            ).values_list("id", flat=True)
        )
        return qs.filter(Q(from_account_id__in=account_ids) | Q(to_account_id__in=account_ids))

    if TenantContext.is_main_church_access_denied():
        return qs.none()

    church_id = SecurityUtils.get_effective_church_id()
    if church_id is None:
        return qs.none()
    return qs.filter(Q(from_church_id=church_id) | Q(to_church_id=church_id))


def get_categories_queryset(organization_id, include_inactive=False):
    """Visibilidade (regra do spec): viewAll OU church_id nulo (categoria
    global) OU church_id == Igreja efetiva do chamador."""
    qs = FinancialCategory.objects.filter(organization_id=organization_id)
    if not include_inactive:
        qs = qs.filter(active=True)
    if SecurityUtils.can_view_all():
        return qs
    church_id = SecurityUtils.get_effective_church_id()
    return qs.filter(Q(church_id__isnull=True) | Q(church_id=church_id))


def get_account_or_404(organization_id, pk):
    try:
        return get_accounts_queryset(organization_id).get(id=pk)
    except FinancialAccount.DoesNotExist:
        raise ResourceNotFoundException("FinancialAccount", pk)


def get_transaction_or_404(organization_id, pk):
    try:
        return get_transactions_queryset(organization_id).get(id=pk)
    except FinancialTransaction.DoesNotExist:
        raise ResourceNotFoundException("FinancialTransaction", pk)


def get_category_or_404(organization_id, pk):
    try:
        return get_categories_queryset(organization_id, include_inactive=True).get(id=pk)
    except FinancialCategory.DoesNotExist:
        raise ResourceNotFoundException("FinancialCategory", pk)


# --- Contas -----------------------------------------------------------

def create_account(data):
    # churchId do corpo só vale para ROOT em modo global; congregationId
    # NUNCA vem do corpo — sempre a unidade (sede ou Congregação) em que o
    # chamador está operando agora.
    if SecurityUtils.can_view_all():
        church_id = data.get("churchId")
    else:
        church_id = SecurityUtils.get_effective_church_id()
    if church_id is None:
        raise BusinessException("Não foi possível determinar a Igreja para esta conta.")

    initial_cents = reais_to_cents(data.get("initialBalance") or 0)
    account = FinancialAccount.objects.create(
        organization_id=TenantContext.get_current_tenant(),
        church_id=church_id,
        congregation_id=TenantContext.get_current_congregation_id(),
        name=data["name"],
        type=data["type"],
        bank_name=data.get("bankName"),
        agency=data.get("agency"),
        account_number=data.get("accountNumber"),
        initial_balance_cents=initial_cents,
        current_balance_cents=initial_cents,
        active=data.get("active", True),
    )
    log_action("CREATE_FINANCIAL_ACCOUNT", "FINANCIAL_ACCOUNT", account.id, None, {"name": account.name})
    return account


def update_account(account, data):
    field_map = {
        "name": "name", "type": "type", "bankName": "bank_name", "agency": "agency",
        "accountNumber": "account_number", "active": "active",
    }
    changed = {}
    for field, attr in field_map.items():
        if field in data:
            changed[attr] = data[field]
            setattr(account, attr, data[field])
    account.save()
    log_action("UPDATE_FINANCIAL_ACCOUNT", "FINANCIAL_ACCOUNT", account.id, None, changed)
    return account


def deactivate_account(account):
    account.active = False
    account.save(update_fields=["active"])
    log_action("DELETE_FINANCIAL_ACCOUNT", "FINANCIAL_ACCOUNT", account.id, None, None)


def debit_if_sufficient(account_id, cents):
    """UPDATE condicional atômico — evita condição de corrida entre checar e
    gravar o saldo sob requisições concorrentes."""
    updated = FinancialAccount.objects.filter(
        id=account_id, current_balance_cents__gte=cents
    ).update(current_balance_cents=F("current_balance_cents") - cents)
    if updated != 1:
        raise BusinessException("Saldo insuficiente na conta de origem")


def credit_account(account_id, cents):
    FinancialAccount.objects.filter(id=account_id).update(
        current_balance_cents=F("current_balance_cents") + cents
    )


# --- Categorias ---------------------------------------------------------

def create_category(data):
    if SecurityUtils.can_view_all():
        church_id = data.get("churchId")
    else:
        church_id = SecurityUtils.get_effective_church_id()
    category = FinancialCategory.objects.create(
        organization_id=TenantContext.get_current_tenant(),
        church_id=church_id,
        name=data["name"],
        type=data["type"],
    )
    log_action("CREATE_FINANCIAL_CATEGORY", "FINANCIAL_CATEGORY", category.id, None, {"name": category.name})
    return category


def update_category(category, data):
    field_map = {"name": "name", "type": "type", "active": "active"}
    for field, attr in field_map.items():
        if field in data:
            setattr(category, attr, data[field])
    category.save()
    log_action("UPDATE_FINANCIAL_CATEGORY", "FINANCIAL_CATEGORY", category.id, None, None)
    return category


def deactivate_category(category):
    category.active = False
    category.save(update_fields=["active"])
    log_action("DELETE_FINANCIAL_CATEGORY", "FINANCIAL_CATEGORY", category.id, None, None)


# --- Transações -----------------------------------------------------------

def create_transaction(data):
    """churchId/congregationId NUNCA vem do corpo: deriva sempre da conta
    escolhida, garantindo que a transação nunca fique com Igreja/Congregação
    diferente da conta a que pertence. O acesso à conta já é validado pelo
    queryset com escopo de tenant em get_account_or_404 antes de chegar aqui."""
    organization_id = TenantContext.get_current_tenant()
    account = get_account_or_404(organization_id, data["accountId"])

    category_id = data.get("categoryId")
    if category_id is not None:
        get_category_or_404(organization_id, category_id)

    cents = reais_to_cents(data["amount"])
    transaction = FinancialTransaction.objects.create(
        organization_id=organization_id,
        church_id=account.church_id,
        congregation_id=account.congregation_id,
        member_id=data.get("memberId"),
        account_id=account.id,
        category_id=category_id,
        type=data["type"],
        description=data.get("description"),
        amount_cents=cents,
        transaction_date=data["transactionDate"],
        status="PENDING",
        payment_method=data.get("paymentMethod"),
        reference=data.get("reference"),
        notes=data.get("notes"),
    )
    log_action("CREATE_FINANCIAL_TRANSACTION", "FINANCIAL_TRANSACTION", transaction.id, None, {"amountCents": cents})
    return transaction


def update_transaction(transaction, data):
    if transaction.status != "PENDING":
        raise BusinessException("Não é possível editar uma transação já confirmada ou cancelada.")

    organization_id = TenantContext.get_current_tenant()
    if "categoryId" in data and data["categoryId"] is not None:
        get_category_or_404(organization_id, data["categoryId"])

    field_map = {
        "categoryId": "category_id", "memberId": "member_id", "description": "description",
        "transactionDate": "transaction_date", "paymentMethod": "payment_method",
        "reference": "reference", "notes": "notes",
    }
    for field, attr in field_map.items():
        if field in data:
            setattr(transaction, attr, data[field])
    if "amount" in data:
        transaction.amount_cents = reais_to_cents(data["amount"])
    transaction.save()
    log_action("UPDATE_FINANCIAL_TRANSACTION", "FINANCIAL_TRANSACTION", transaction.id, None, None)
    return transaction


def confirm_transaction(transaction):
    if transaction.status != "PENDING":
        raise BusinessException("Apenas transações pendentes podem ser confirmadas.")

    if transaction.type == "EXPENSE":
        debit_if_sufficient(transaction.account_id, transaction.amount_cents)
    else:
        credit_account(transaction.account_id, transaction.amount_cents)

    transaction.status = "CONFIRMED"
    transaction.confirmed_at = timezone.now()
    transaction.approved_by = TenantContext.get_current_user_id()
    transaction.save(update_fields=["status", "confirmed_at", "approved_by"])
    log_action("CONFIRM_FINANCIAL_TRANSACTION", "FINANCIAL_TRANSACTION", transaction.id, None, None)
    return transaction


def cancel_transaction(transaction, reason=None):
    if transaction.status == "CANCELLED":
        raise BusinessException("Transação já está cancelada.")

    if transaction.status == "CONFIRMED":
        # Estorna o efeito no saldo que o confirm() havia aplicado.
        if transaction.type == "EXPENSE":
            credit_account(transaction.account_id, transaction.amount_cents)
        else:
            debit_if_sufficient(transaction.account_id, transaction.amount_cents)

    transaction.status = "CANCELLED"
    transaction.cancelled_at = timezone.now()
    transaction.save(update_fields=["status", "cancelled_at"])
    log_action("CANCEL_FINANCIAL_TRANSACTION", "FINANCIAL_TRANSACTION", transaction.id, None, {"reason": reason})
    return transaction


def delete_transaction(transaction):
    if transaction.status != "PENDING":
        raise BusinessException("Não é possível excluir uma transação já confirmada ou cancelada.")
    log_action("DELETE_FINANCIAL_TRANSACTION", "FINANCIAL_TRANSACTION", transaction.id, None, None)
    transaction.delete()


def save_transaction_attachment(transaction, uploaded_file):
    import os
    import uuid

    from django.conf import settings

    ext = os.path.splitext(uploaded_file.name)[1][:20]
    filename = f"{uuid.uuid4().hex}{ext}"
    saved_path = default_storage.save(f"finance/{filename}", uploaded_file)
    transaction.attachment_url = f"{settings.MEDIA_URL}{saved_path}"
    transaction.save(update_fields=["attachment_url"])
    log_action("ATTACH_FINANCIAL_TRANSACTION_FILE", "FINANCIAL_TRANSACTION", transaction.id, None, None)
    return transaction


# --- Transferências -------------------------------------------------------

def create_transfer(data):
    organization_id = TenantContext.get_current_tenant()
    from_account_id = data["fromAccountId"]
    to_account_id = data["toAccountId"]
    if from_account_id == to_account_id:
        raise BusinessException("A conta de origem e destino não podem ser a mesma.")

    from_account = get_account_or_404(organization_id, from_account_id)
    to_account = get_account_or_404(organization_id, to_account_id)

    # Nenhuma exceção para ninguém, nem ROOT: transferência entre Igrejas
    # diferentes é sempre rejeitada.
    if from_account.church_id != to_account.church_id:
        raise BusinessException("Não é permitido transferir entre contas de Igrejas diferentes.")

    cents = reais_to_cents(data["amount"])
    debit_if_sufficient(from_account.id, cents)
    credit_account(to_account.id, cents)

    transfer = FinancialTransfer.objects.create(
        organization_id=organization_id,
        from_account_id=from_account.id,
        to_account_id=to_account.id,
        from_church_id=from_account.church_id,
        to_church_id=to_account.church_id,
        amount_cents=cents,
        transfer_date=data.get("transferDate") or timezone.now().date(),
        description=data.get("description"),
        status="CONFIRMED",
    )
    log_action("CREATE_FINANCIAL_TRANSFER", "FINANCIAL_TRANSFER", transfer.id, None, {"amountCents": cents})
    return transfer


# --- Resumo (/finance/summary) ---------------------------------------------

def build_summary(request):
    organization_id = TenantContext.get_current_tenant()
    start_date = request.query_params.get("startDate")
    end_date = request.query_params.get("endDate")

    tx_qs = get_transactions_queryset(organization_id)
    if start_date:
        tx_qs = tx_qs.filter(transaction_date__gte=start_date)
    if end_date:
        tx_qs = tx_qs.filter(transaction_date__lte=end_date)

    confirmed = tx_qs.filter(status="CONFIRMED")
    total_revenue_cents = confirmed.filter(type="REVENUE").aggregate(s=Sum("amount_cents"))["s"] or 0
    total_expense_cents = confirmed.filter(type="EXPENSE").aggregate(s=Sum("amount_cents"))["s"] or 0
    pending_count = tx_qs.filter(status="PENDING").count()

    accounts_qs = get_accounts_queryset(organization_id)
    total_assets_cents = accounts_qs.aggregate(s=Sum("current_balance_cents"))["s"] or 0

    return {
        "totalRevenue": cents_to_reais(total_revenue_cents),
        "totalExpense": cents_to_reais(total_expense_cents),
        "balance": cents_to_reais(total_revenue_cents - total_expense_cents),
        "totalAssetsBalance": cents_to_reais(total_assets_cents),
        "pendingTransactions": pending_count,
        "revenueByCategory": _group_by_category(confirmed.filter(type="REVENUE")),
        "expenseByCategory": _group_by_category(confirmed.filter(type="EXPENSE")),
    }


def _group_by_category(queryset):
    rows = queryset.values("category_id").annotate(total=Sum("amount_cents")).order_by()
    category_ids = [row["category_id"] for row in rows if row["category_id"] is not None]
    names = dict(FinancialCategory.objects.filter(id__in=category_ids).values_list("id", "name"))

    result = []
    for row in rows:
        category_id = row["category_id"]
        result.append({
            "categoryId": category_id,
            "categoryName": names.get(category_id, "—") if category_id is not None else "Sem categoria",
            "amount": cents_to_reais(row["total"] or 0),
        })
    return result
