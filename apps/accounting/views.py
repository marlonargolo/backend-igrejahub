from django.http import HttpResponse

from apps.common.exceptions import BusinessException, MissingParameterError, ResourceNotFoundException
from apps.common.pagination import paginate
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from . import services
from .models import AccountingObservation, AccountingPeriod, ChartOfAccount, JournalEntry
from .serializers import (
    AccountingObservationReadDto,
    AccountingObservationWriteDto,
    AccountingPeriodDto,
    ChartOfAccountDto,
    CreateAccountingPeriodSerializer,
    CreateChartOfAccountSerializer,
    CreateJournalEntrySerializer,
    CreateObservationSerializer,
    ExportSerializer,
    JournalEntryDto,
    UpdateChartOfAccountSerializer,
    UpdateObservationSerializer,
)


def _require_date_param(request, name):
    value = request.query_params.get(name)
    if not value:
        raise MissingParameterError(name)
    return value


# ---------------------------------------------------------------------------
# Chart of accounts
# ---------------------------------------------------------------------------

class ChartOfAccountListView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_VIEW")]

    def get(self, request):
        qs = services.get_chart_of_accounts_queryset(TenantContext.get_current_tenant())
        active = request.query_params.get("active")
        if active is not None:
            qs = qs.filter(active=active.lower() in ("true", "1"))
        account_type = request.query_params.get("accountType")
        if account_type:
            qs = qs.filter(account_type=account_type)
        qs = qs.order_by("code")
        return api_success(paginate(request, qs, ChartOfAccountDto))

    def post(self, request):
        self._check(request, "ACCOUNTING_CREATE")
        serializer = CreateChartOfAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account = services.create_chart_of_account(TenantContext.get_current_tenant(), serializer.validated_data)
        return api_success(ChartOfAccountDto(account).data)

    @staticmethod
    def _check(request, perm):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission(perm)):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


class ChartOfAccountDetailView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_VIEW")]

    def _get(self, pk):
        try:
            return services.get_chart_of_accounts_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except ChartOfAccount.DoesNotExist:
            raise ResourceNotFoundException("ChartOfAccount", pk)

    def get(self, request, pk):
        return api_success(ChartOfAccountDto(self._get(pk)).data)

    def put(self, request, pk):
        self._check(request, "ACCOUNTING_UPDATE")
        account = self._get(pk)
        serializer = UpdateChartOfAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account = services.update_chart_of_account(account, serializer.validated_data)
        return api_success(ChartOfAccountDto(account).data)

    def delete(self, request, pk):
        self._check(request, "ACCOUNTING_UPDATE")
        account = self._get(pk)
        services.delete_chart_of_account(account)
        return api_success()

    @staticmethod
    def _check(request, perm):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission(perm)):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


# ---------------------------------------------------------------------------
# Journal entries
# ---------------------------------------------------------------------------

class JournalEntryListView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_VIEW")]

    def get(self, request):
        qs = services.get_journal_entries_queryset(TenantContext.get_current_tenant())
        status_param = request.query_params.get("status")
        if status_param:
            qs = qs.filter(status__iexact=status_param)
        start_date = request.query_params.get("startDate")
        if start_date:
            qs = qs.filter(entry_date__gte=start_date)
        end_date = request.query_params.get("endDate")
        if end_date:
            qs = qs.filter(entry_date__lte=end_date)
        return api_success(paginate(request, qs, JournalEntryDto))

    def post(self, request):
        self._check(request, "ACCOUNTING_CREATE")
        serializer = CreateJournalEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        entry = services.create_journal_entry(TenantContext.get_current_tenant(), serializer.validated_data)
        return api_success(JournalEntryDto(entry).data)

    @staticmethod
    def _check(request, perm):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission(perm)):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


class JournalEntryDetailView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_VIEW")]

    def _get(self, pk):
        try:
            return services.get_journal_entries_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except JournalEntry.DoesNotExist:
            raise ResourceNotFoundException("JournalEntry", pk)

    def get(self, request, pk):
        return api_success(JournalEntryDto(self._get(pk)).data)


class JournalEntryPostView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_ADMIN")]

    def post(self, request, pk):
        try:
            entry = services.get_journal_entries_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except JournalEntry.DoesNotExist:
            raise ResourceNotFoundException("JournalEntry", pk)
        entry = services.post_journal_entry(entry)
        return api_success(JournalEntryDto(entry).data)


class JournalEntryCancelView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_ADMIN")]

    def post(self, request, pk):
        try:
            entry = services.get_journal_entries_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except JournalEntry.DoesNotExist:
            raise ResourceNotFoundException("JournalEntry", pk)
        entry = services.cancel_journal_entry(entry, request.data.get("reason"))
        return api_success(JournalEntryDto(entry).data)


# ---------------------------------------------------------------------------
# Accounting periods
# ---------------------------------------------------------------------------

class AccountingPeriodListView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_VIEW")]

    def get(self, request):
        qs = services.get_periods_queryset(TenantContext.get_current_tenant()).order_by("-start_date")
        return api_success(paginate(request, qs, AccountingPeriodDto))

    def post(self, request):
        self._check(request, "ACCOUNTING_ADMIN")
        serializer = CreateAccountingPeriodSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        period = services.create_period(TenantContext.get_current_tenant(), serializer.validated_data)
        return api_success(AccountingPeriodDto(period).data)

    @staticmethod
    def _check(request, perm):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission(perm)):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


class AccountingPeriodCloseView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_ADMIN")]

    def post(self, request, pk):
        try:
            period = services.get_periods_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except AccountingPeriod.DoesNotExist:
            raise ResourceNotFoundException("AccountingPeriod", pk)
        period = services.close_period(period)
        return api_success(AccountingPeriodDto(period).data)


class AccountingPeriodReopenView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_ADMIN")]

    def post(self, request, pk):
        try:
            period = services.get_periods_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except AccountingPeriod.DoesNotExist:
            raise ResourceNotFoundException("AccountingPeriod", pk)
        period = services.reopen_period(period)
        return api_success(AccountingPeriodDto(period).data)


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

class TrialBalanceView(BaseAPIView):
    """Contrato real do frontend (accounting.service.ts::getTrialBalance):
    um único parâmetro `date`, resposta é um array puro (não envelope de
    paginação)."""

    permission_classes = [HasPermission("ACCOUNTING_REPORT")]

    def get(self, request):
        as_of_date = _require_date_param(request, "date")
        data = services.get_trial_balance(TenantContext.get_current_tenant(), as_of_date)
        return api_success(data)


class IncomeStatementView(BaseAPIView):
    """Contrato real do frontend (accounting.service.ts::getIncomeStatement):
    parâmetros `date_from`/`date_to` (snake_case), resposta apenas com
    totais em snake_case."""

    permission_classes = [HasPermission("ACCOUNTING_REPORT")]

    def get(self, request):
        date_from = _require_date_param(request, "date_from")
        date_to = _require_date_param(request, "date_to")
        data = services.get_income_statement(TenantContext.get_current_tenant(), date_from, date_to)
        return api_success(data)


class BalanceSheetView(BaseAPIView):
    """Contrato real do frontend (accounting.service.ts::getBalanceSheet):
    um único parâmetro `date`, resposta apenas com totais em snake_case."""

    permission_classes = [HasPermission("ACCOUNTING_REPORT")]

    def get(self, request):
        as_of_date = _require_date_param(request, "date")
        data = services.get_balance_sheet(TenantContext.get_current_tenant(), as_of_date)
        return api_success(data)


class AccountingOverviewView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_REPORT")]

    def get(self, request):
        data = services.get_overview(TenantContext.get_current_tenant())
        return api_success(data)


class AccountingExportView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_EXPORT")]

    def post(self, request):
        serializer = ExportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        csv_content = services.export_journal_entries_csv(
            TenantContext.get_current_tenant(), data.get("startDate"), data.get("endDate")
        )
        response = HttpResponse(csv_content, content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="accounting_export.csv"'
        return response


# ---------------------------------------------------------------------------
# Observations
# ---------------------------------------------------------------------------

class AccountingObservationListView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_VIEW")]

    def get(self, request, transaction_id):
        observations = services.get_observations(TenantContext.get_current_tenant(), transaction_id)
        return api_success(AccountingObservationReadDto(observations, many=True).data)

    def post(self, request, transaction_id):
        self._check(request, "ACCOUNTING_CREATE")
        serializer = CreateObservationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        observation = services.create_observation(
            TenantContext.get_current_tenant(), transaction_id, serializer.validated_data["observation"]
        )
        return api_success(AccountingObservationWriteDto(observation).data)

    @staticmethod
    def _check(request, perm):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission(perm)):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


class AccountingObservationDetailView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_UPDATE")]

    def _get(self, transaction_id, pk):
        try:
            return AccountingObservation.objects.get(
                organization_id=TenantContext.get_current_tenant(), transaction_id=transaction_id, id=pk
            )
        except AccountingObservation.DoesNotExist:
            raise ResourceNotFoundException("AccountingObservation", pk)

    def put(self, request, transaction_id, pk):
        observation = self._get(transaction_id, pk)
        serializer = UpdateObservationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        observation = services.update_observation(observation, serializer.validated_data["observation"])
        return api_success(AccountingObservationWriteDto(observation).data)

    def delete(self, request, transaction_id, pk):
        observation = self._get(transaction_id, pk)
        services.delete_observation(observation)
        return api_success()


# ---------------------------------------------------------------------------
# Reconciliation
# ---------------------------------------------------------------------------

def _reconcile_summary(transaction_obj):
    """Resposta mínima e auto-contida (não depende de um serializer do app
    finance, que é responsabilidade de outro engenheiro em paralelo)."""
    reconciled_at = getattr(transaction_obj, "reconciled_at", None)
    return {
        "id": transaction_obj.id,
        "reconciled": getattr(transaction_obj, "reconciled", None),
        "reconciledAt": reconciled_at.isoformat() if reconciled_at else None,
        "reconciledBy": getattr(transaction_obj, "reconciled_by", None),
    }


class ReconcileTransactionView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_UPDATE")]

    def patch(self, request, pk):
        transaction_obj = services.reconcile_transaction(TenantContext.get_current_tenant(), pk)
        return api_success(_reconcile_summary(transaction_obj))


class UnreconcileTransactionView(BaseAPIView):
    permission_classes = [HasPermission("ACCOUNTING_UPDATE")]

    def patch(self, request, pk):
        transaction_obj = services.unreconcile_transaction(TenantContext.get_current_tenant(), pk)
        return api_success(_reconcile_summary(transaction_obj))
