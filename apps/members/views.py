from apps.common.exceptions import BusinessException, ResourceNotFoundException
from apps.common.pagination import paginate
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from .models import Member, MemberDocument
from .serializers import (
    CreateMemberSerializer,
    MemberDocumentDto,
    MemberDto,
    MemberTransferDto,
    TransferMemberSerializer,
    UpdateMemberSerializer,
)
from .services import get_members_queryset, get_transfers_queryset, transfer_member


class MemberListView(BaseAPIView):
    permission_classes = [HasPermission("MEMBER_VIEW")]

    def get(self, request):
        qs = get_members_queryset(TenantContext.get_current_tenant())
        params = request.query_params
        # churchId/congregationId só filtram de fato para ROOT em modo global:
        # para quem já está preso a uma Igreja/Congregação, get_members_queryset
        # já aplicou o escopo correto e não pode ser alargado por query param.
        if SecurityUtils.can_view_all():
            if params.get("churchId"):
                qs = qs.filter(church_id=params["churchId"])
            if params.get("congregationId"):
                qs = qs.filter(congregation_id=params["congregationId"])
        search = params.get("search")
        if search:
            qs = qs.filter(name__icontains=search)
        status = params.get("status")
        if status:
            qs = qs.filter(status__iexact=status)
        qs = qs.order_by("name")
        return api_success(paginate(request, qs, MemberDto))

    def post(self, request):
        self._check(request, "MEMBER_CREATE")
        serializer = CreateMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if SecurityUtils.can_view_all():
            church_id = data.get("churchId")
            if not church_id:
                raise BusinessException("Selecione a Igreja para o membro.")
            congregation_id = data.get("congregationId")
        else:
            church_id = SecurityUtils.get_effective_church_id()
            if not church_id:
                raise BusinessException("Selecione a Igreja para o membro.")
            congregation_id = TenantContext.get_current_congregation_id() or data.get("congregationId")

        member = Member.objects.create(
            organization_id=TenantContext.get_current_tenant(),
            church_id=church_id,
            congregation_id=congregation_id,
            name=data["name"],
            email=data.get("email"), phone=data.get("phone"), rg=data.get("rg"), cpf=data.get("cpf"),
            birth_date=data.get("birthDate"), gender=data.get("gender"),
            marital_status=data.get("maritalStatus"), profession=data.get("profession"),
            baptism_date=data.get("baptismDate"), member_since=data.get("memberSince"),
            address=data.get("address"), notes=data.get("notes"), cargo=data.get("cargo"),
            funcoes=data.get("funcoes"), role=data.get("role"), status=data.get("status") or "ATIVO",
        )
        return api_success(MemberDto(member).data)

    @staticmethod
    def _check(request, perm):
        from apps.common.exceptions import BusinessException

        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission(perm)):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


class MemberDetailView(BaseAPIView):
    permission_classes = [HasPermission("MEMBER_VIEW")]

    def _get(self, pk):
        try:
            return get_members_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except Member.DoesNotExist:
            raise ResourceNotFoundException("Member", pk)

    def get(self, request, pk):
        return api_success(MemberDto(self._get(pk)).data)

    def put(self, request, pk):
        member = self._get(pk)
        serializer = UpdateMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        field_map = {
            "churchId": "church_id", "congregationId": "congregation_id", "name": "name",
            "email": "email", "phone": "phone", "rg": "rg", "cpf": "cpf",
            "birthDate": "birth_date", "gender": "gender", "maritalStatus": "marital_status",
            "profession": "profession", "baptismDate": "baptism_date", "memberSince": "member_since",
            "address": "address", "notes": "notes", "cargo": "cargo", "funcoes": "funcoes",
            "role": "role", "status": "status",
        }
        for field, attr in field_map.items():
            if field in serializer.validated_data:
                setattr(member, attr, serializer.validated_data[field])
        member.save()
        return api_success(MemberDto(member).data)

    def delete(self, request, pk):
        member = self._get(pk)
        member.deleted = True
        member.save(update_fields=["deleted"])
        return api_success()


class MemberAvatarView(BaseAPIView):
    permission_classes = [HasPermission("MEMBER_UPDATE")]

    def post(self, request, pk):
        member = get_members_queryset(TenantContext.get_current_tenant()).filter(id=pk).first()
        if not member:
            raise ResourceNotFoundException("Member", pk)
        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            raise BusinessException("Parâmetro obrigatório ausente: 'file'")

        import os
        import uuid

        from django.conf import settings
        from django.core.files.storage import default_storage

        ext = os.path.splitext(uploaded_file.name)[1]
        saved_path = default_storage.save(f"member_avatars/{uuid.uuid4()}{ext}", uploaded_file)
        member.avatar_url = settings.MEDIA_URL + saved_path
        member.save(update_fields=["avatar_url"])
        return api_success({"avatarUrl": member.avatar_url})


class MemberDocumentsView(BaseAPIView):
    permission_classes = [HasPermission("MEMBER_VIEW")]

    def get(self, request, pk):
        qs = MemberDocument.objects.filter(
            member_id=pk, organization_id=TenantContext.get_current_tenant()
        ).order_by("-created_at")
        return api_success(MemberDocumentDto(qs, many=True).data)

    def post(self, request, pk):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission("MEMBER_UPDATE")):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)
        member = get_members_queryset(TenantContext.get_current_tenant()).filter(id=pk).first()
        if not member:
            raise ResourceNotFoundException("Member", pk)
        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            raise BusinessException("Parâmetro obrigatório ausente: 'file'")
        doc_type = request.data.get("documentType") or "OUTROS"

        import uuid

        from django.conf import settings
        from django.core.files.storage import default_storage

        saved_path = default_storage.save(f"member_documents/{uuid.uuid4()}_{uploaded_file.name}", uploaded_file)
        document = MemberDocument.objects.create(
            organization_id=TenantContext.get_current_tenant(),
            member_id=pk,
            doc_type=doc_type,
            file_name=uploaded_file.name,
            file_url=settings.MEDIA_URL + saved_path,
            file_type=uploaded_file.content_type,
            file_size=uploaded_file.size,
            uploaded_by=request.user.id,
        )
        return api_success(MemberDocumentDto(document).data)


class MemberDocumentDetailView(BaseAPIView):
    permission_classes = [HasPermission("MEMBER_UPDATE")]

    def delete(self, request, pk, document_id):
        try:
            document = MemberDocument.objects.get(
                id=document_id, member_id=pk, organization_id=TenantContext.get_current_tenant()
            )
        except MemberDocument.DoesNotExist:
            raise ResourceNotFoundException("MemberDocument", document_id)
        document.delete()
        return api_success()


class MemberTransfersView(BaseAPIView):
    permission_classes = [HasPermission("MEMBER_VIEW")]

    def get(self, request):
        qs = get_transfers_queryset(TenantContext.get_current_tenant()).order_by("-transferred_at")
        return api_success(paginate(request, qs, MemberTransferDto))


class MemberTransferView(BaseAPIView):
    permission_classes = [HasPermission("MEMBER_UPDATE")]

    def post(self, request, pk):
        try:
            member = get_members_queryset(TenantContext.get_current_tenant()).get(id=pk)
        except Member.DoesNotExist:
            raise ResourceNotFoundException("Member", pk)
        serializer = TransferMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transfer = transfer_member(
            member, serializer.validated_data.get("toCongregationId"), serializer.validated_data.get("reason")
        )
        return api_success(MemberTransferDto(transfer).data)
