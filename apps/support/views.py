from apps.audit.services import log_action
from apps.common.exceptions import ResourceNotFoundException
from apps.common.responses import api_success
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from .models import SupportMessage, SupportTicket
from .serializers import (
    AddSupportMessageSerializer,
    CreateSupportTicketSerializer,
    SupportMessageDto,
    SupportTicketDto,
)
from .services import create_ticket, get_tickets_queryset


class SupportTicketListView(BaseAPIView):
    def get(self, request):
        """Contrato real do frontend (support.service.ts::list): array puro,
        sem envelope de paginação."""
        qs = get_tickets_queryset(TenantContext.get_current_tenant()).order_by("-created_at")
        return api_success(SupportTicketDto(qs, many=True).data)

    def post(self, request):
        serializer = CreateSupportTicketSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        ticket = create_ticket(
            request.user, data["title"], data["category"], data.get("priority"), data["descricao"]
        )
        log_action("CREATE_SUPPORT_TICKET", "SUPPORT_TICKET", ticket.id, None, {"title": ticket.title})
        return api_success(SupportTicketDto(ticket).data)


class SupportTicketDetailView(BaseAPIView):
    def _get(self, pk):
        try:
            return get_tickets_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except SupportTicket.DoesNotExist:
            raise ResourceNotFoundException("SupportTicket", pk)

    def get(self, request, pk):
        return api_success(SupportTicketDto(self._get(pk)).data)


class SupportTicketMessagesView(BaseAPIView):
    def post(self, request, pk):
        try:
            ticket = get_tickets_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except SupportTicket.DoesNotExist:
            raise ResourceNotFoundException("SupportTicket", pk)
        serializer = AddSupportMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = SupportMessage.objects.create(
            ticket=ticket,
            autor=request.user.name,
            texto=serializer.validated_data["message"],
            tipo="cliente",
        )
        log_action("ADD_SUPPORT_MESSAGE", "SUPPORT_TICKET", ticket.id, None, {"message": message.texto})
        return api_success(SupportMessageDto(message).data)


class SupportTicketCloseView(BaseAPIView):
    def patch(self, request, pk):
        try:
            ticket = get_tickets_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except SupportTicket.DoesNotExist:
            raise ResourceNotFoundException("SupportTicket", pk)
        ticket.status = "FECHADO"
        ticket.save(update_fields=["status"])
        log_action("CLOSE_SUPPORT_TICKET", "SUPPORT_TICKET", ticket.id, None, {"status": "FECHADO"})
        return api_success(SupportTicketDto(ticket).data)
