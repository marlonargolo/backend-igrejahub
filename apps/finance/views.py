from apps.common.exceptions import BusinessException
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from . import services
from .serializers import (
    CreateAccountSerializer,
    CreateCategorySerializer,
    CreateTransactionSerializer,
    CreateTransferSerializer,
    FinancialAccountDto,
    FinancialCategoryDto,
    FinancialTransactionDto,
    FinancialTransferDto,
    UpdateAccountSerializer,
    UpdateCategorySerializer,
    UpdateTransactionSerializer,
)


# --- Contas -----------------------------------------------------------

class FinancialAccountListView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request):
        qs = services.get_accounts_queryset(TenantContext.get_current_tenant()).order_by("name")
        return api_success(services.paginate_page(request, qs, FinancialAccountDto))

    def post(self, request):
        services.check_permission(request, "FINANCE_CREATE")
        serializer = CreateAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account = services.create_account(serializer.validated_data)
        return api_success(FinancialAccountDto(account).data)


class FinancialAccountActiveView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request):
        qs = services.get_accounts_queryset(TenantContext.get_current_tenant()).filter(active=True).order_by("name")
        return api_success(FinancialAccountDto(qs, many=True).data)


class FinancialAccountByUnitView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request):
        raw = request.query_params.get("congregationId")
        congregation_id = None
        if raw not in (None, ""):
            try:
                congregation_id = int(raw)
            except (TypeError, ValueError):
                congregation_id = None
        qs = services.get_accounts_queryset(TenantContext.get_current_tenant()).filter(
            congregation_id=congregation_id
        ).order_by("name")
        return api_success(FinancialAccountDto(qs, many=True).data)


class FinancialAccountDetailView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request, pk):
        account = services.get_account_or_404(TenantContext.get_current_tenant(), pk)
        return api_success(FinancialAccountDto(account).data)

    def put(self, request, pk):
        services.check_permission(request, "FINANCE_UPDATE")
        account = services.get_account_or_404(TenantContext.get_current_tenant(), pk)
        serializer = UpdateAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account = services.update_account(account, serializer.validated_data)
        return api_success(FinancialAccountDto(account).data)

    def delete(self, request, pk):
        services.check_permission(request, "FINANCE_UPDATE")
        account = services.get_account_or_404(TenantContext.get_current_tenant(), pk)
        services.deactivate_account(account)
        return api_success()


# --- Categorias ---------------------------------------------------------

class FinancialCategoryListView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request):
        qs = services.get_categories_queryset(TenantContext.get_current_tenant()).order_by("name")
        return api_success(FinancialCategoryDto(qs, many=True).data)

    def post(self, request):
        services.check_permission(request, "FINANCE_CREATE")
        serializer = CreateCategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = services.create_category(serializer.validated_data)
        return api_success(FinancialCategoryDto(category).data)


class FinancialCategoryActiveView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request):
        qs = services.get_categories_queryset(TenantContext.get_current_tenant()).filter(active=True)
        category_type = request.query_params.get("type")
        if category_type:
            qs = qs.filter(type=category_type)
        qs = qs.order_by("name")
        return api_success(FinancialCategoryDto(qs, many=True).data)


class FinancialCategoryDetailView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request, pk):
        category = services.get_category_or_404(TenantContext.get_current_tenant(), pk)
        return api_success(FinancialCategoryDto(category).data)

    def put(self, request, pk):
        services.check_permission(request, "FINANCE_UPDATE")
        category = services.get_category_or_404(TenantContext.get_current_tenant(), pk)
        serializer = UpdateCategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = services.update_category(category, serializer.validated_data)
        return api_success(FinancialCategoryDto(category).data)

    def delete(self, request, pk):
        services.check_permission(request, "FINANCE_UPDATE")
        category = services.get_category_or_404(TenantContext.get_current_tenant(), pk)
        services.deactivate_category(category)
        return api_success()


# --- Transações -----------------------------------------------------------

class FinancialTransactionListView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request):
        qs = services.get_transactions_queryset(TenantContext.get_current_tenant())
        qs = _apply_transaction_filters(request, qs)
        return api_success(services.paginate_page(request, qs, FinancialTransactionDto))

    def post(self, request):
        services.check_permission(request, "FINANCE_CREATE")
        serializer = CreateTransactionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transaction = services.create_transaction(serializer.validated_data)
        return api_success(FinancialTransactionDto(transaction).data)


def _apply_transaction_filters(request, qs):
    params = request.query_params
    account_id = params.get("accountId")
    if account_id:
        qs = qs.filter(account_id=account_id)
    category_id = params.get("categoryId")
    if category_id:
        qs = qs.filter(category_id=category_id)
    status = params.get("status")
    if status:
        qs = qs.filter(status__iexact=status)
    tx_type = params.get("type")
    if tx_type:
        qs = qs.filter(type__iexact=tx_type)
    start_date = params.get("startDate")
    if start_date:
        qs = qs.filter(transaction_date__gte=start_date)
    end_date = params.get("endDate")
    if end_date:
        qs = qs.filter(transaction_date__lte=end_date)
    return qs


class FinancialTransactionsByMemberView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request, member_id):
        qs = services.get_transactions_queryset(TenantContext.get_current_tenant()).filter(member_id=member_id)
        return api_success(services.paginate_page(request, qs, FinancialTransactionDto))


class FinancialTransactionDetailView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request, pk):
        transaction = services.get_transaction_or_404(TenantContext.get_current_tenant(), pk)
        return api_success(FinancialTransactionDto(transaction).data)

    def put(self, request, pk):
        services.check_permission(request, "FINANCE_UPDATE")
        transaction = services.get_transaction_or_404(TenantContext.get_current_tenant(), pk)
        serializer = UpdateTransactionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transaction = services.update_transaction(transaction, serializer.validated_data)
        return api_success(FinancialTransactionDto(transaction).data)

    def delete(self, request, pk):
        services.check_permission(request, "FINANCE_UPDATE")
        transaction = services.get_transaction_or_404(TenantContext.get_current_tenant(), pk)
        services.delete_transaction(transaction)
        return api_success()


class FinancialTransactionConfirmView(BaseAPIView):
    """Contrato real do frontend (finance.service.ts::confirm): POST, não
    PATCH."""

    permission_classes = [HasPermission("FINANCE_UPDATE")]

    def post(self, request, pk):
        transaction = services.get_transaction_or_404(TenantContext.get_current_tenant(), pk)
        transaction = services.confirm_transaction(transaction)
        return api_success(FinancialTransactionDto(transaction).data)


class FinancialTransactionCancelView(BaseAPIView):
    """Contrato real do frontend (finance.service.ts::cancel): POST com
    `reason` opcional no corpo, não PATCH."""

    permission_classes = [HasPermission("FINANCE_UPDATE")]

    def post(self, request, pk):
        transaction = services.get_transaction_or_404(TenantContext.get_current_tenant(), pk)
        transaction = services.cancel_transaction(transaction, request.data.get("reason"))
        return api_success(FinancialTransactionDto(transaction).data)


class FinancialTransactionAttachmentView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_UPDATE")]

    def post(self, request, pk):
        transaction = services.get_transaction_or_404(TenantContext.get_current_tenant(), pk)
        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            raise BusinessException("Arquivo é obrigatório", code="MISSING_PARAMETER", status=400)
        transaction = services.save_transaction_attachment(transaction, uploaded_file)
        return api_success(FinancialTransactionDto(transaction).data)


# --- Transferências -------------------------------------------------------

class FinancialTransferListView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request):
        qs = services.get_transfers_queryset(TenantContext.get_current_tenant())
        return api_success(FinancialTransferDto(qs, many=True).data)

    def post(self, request):
        services.check_permission(request, "FINANCE_CREATE")
        serializer = CreateTransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transfer = services.create_transfer(serializer.validated_data)
        return api_success(FinancialTransferDto(transfer).data)


# --- Resumo -----------------------------------------------------------

class FinancialSummaryView(BaseAPIView):
    permission_classes = [HasPermission("FINANCE_VIEW")]

    def get(self, request):
        return api_success(services.build_summary(request))
