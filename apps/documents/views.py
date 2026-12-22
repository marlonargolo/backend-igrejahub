import os

from django.core.paginator import EmptyPage, Paginator
from django.http import FileResponse

from apps.audit.services import log_action
from apps.common.exceptions import BusinessException, ResourceNotFoundException
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from .models import Document
from .services import get_documents_queryset, save_uploaded_file


def _build_document_dict(document):
    created_at = document.created_at.isoformat() if document.created_at else ""
    return {
        "id": document.id,
        "churchId": document.church_id,
        "congregationId": document.congregation_id if document.congregation_id is not None else "",
        "title": document.title,
        "description": document.description or "",
        "fileName": document.file_name,
        "fileUrl": document.file_url,
        "fileType": document.file_type or "",
        "fileSize": document.file_size or 0,
        "uploadedBy": document.uploaded_by,
        "createdAt": created_at,
    }


def _paginate_documents(request, queryset, default_size=20, max_size=200):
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
        page_number = page_obj.number if page_obj else page_param + 1
    except EmptyPage:
        items = []
        page_number = page_param + 1

    return {
        "data": [_build_document_dict(doc) for doc in items],
        "meta": {
            "page": page_number,
            "pageSize": size,
            "total": total,
            "totalPages": total_pages,
        },
    }


def _resolve_upload_scope(request):
    """churchId/congregationId do multipart só valem para ROOT em modo
    global (e nesse caso churchId é obrigatório); para qualquer outro
    chamador vêm do TenantContext, ignorando o que vier no form."""
    if SecurityUtils.can_view_all():
        church_id = request.data.get("churchId")
        if not church_id:
            raise BusinessException("Selecione a Igreja para o documento.")
        try:
            church_id = int(church_id)
        except (TypeError, ValueError):
            raise BusinessException("Selecione a Igreja para o documento.")
        congregation_id = request.data.get("congregationId")
        try:
            congregation_id = int(congregation_id) if congregation_id not in (None, "") else None
        except (TypeError, ValueError):
            congregation_id = None
        return church_id, congregation_id

    church_id = SecurityUtils.get_effective_church_id()
    congregation_id = TenantContext.get_current_congregation_id()
    return church_id, congregation_id


def _check_delete_scope(document):
    """Mesma regra de escopo da listagem, aplicada a um único documento:
    não-ROOT não pode apagar documento fora do seu escopo."""
    if SecurityUtils.can_view_all():
        return
    congregation_id = TenantContext.get_current_congregation_id()
    if congregation_id is not None:
        if document.congregation_id != congregation_id:
            raise BusinessException("Acesso não autorizado a este documento", code="TENANT_ACCESS_DENIED", status=403)
        return
    if TenantContext.is_main_church_access_denied():
        raise BusinessException("Acesso não autorizado a este documento", code="TENANT_ACCESS_DENIED", status=403)
    church_id = SecurityUtils.get_effective_church_id()
    if church_id is None or document.church_id != church_id:
        raise BusinessException("Acesso não autorizado a este documento", code="TENANT_ACCESS_DENIED", status=403)


class DocumentListView(BaseAPIView):
    permission_classes = [HasPermission("SETTINGS_VIEW")]

    def get(self, request):
        qs = get_documents_queryset(TenantContext.get_current_tenant()).order_by("-created_at")
        # adminService.churchDocuments() (ROOT) filtra por churchId via query param.
        if SecurityUtils.can_view_all():
            church_id = request.query_params.get("churchId")
            if church_id:
                qs = qs.filter(church_id=church_id)
        return api_success(_paginate_documents(request, qs))

    def post(self, request):
        self._check(request, "SETTINGS_UPDATE")
        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            raise BusinessException("Parâmetro obrigatório ausente: 'file'")
        title = request.data.get("title")
        if not title:
            raise BusinessException("Parâmetro obrigatório ausente: 'title'")

        church_id, congregation_id = _resolve_upload_scope(request)
        file_name, file_url, file_size, content_type = save_uploaded_file(uploaded_file)

        document = Document.objects.create(
            organization_id=TenantContext.get_current_tenant(),
            church_id=church_id,
            congregation_id=congregation_id,
            title=title,
            description=request.data.get("description"),
            file_name=file_name,
            file_url=file_url,
            file_type=content_type,
            file_size=file_size,
            uploaded_by=TenantContext.get_current_user_id(),
        )
        log_action("UPLOAD_DOCUMENT", "DOCUMENT", document.id, None, {"title": title, "fileName": file_name})
        return api_success(_build_document_dict(document))

    @staticmethod
    def _check(request, perm):
        if not (request.user.has_permission("ROOT_ACCESS") or request.user.has_permission(perm)):
            raise BusinessException("Acesso negado", code="ACCESS_DENIED", status=403)


class DocumentDetailView(BaseAPIView):
    permission_classes = [HasPermission("SETTINGS_UPDATE")]

    def _get(self, pk):
        try:
            return Document.objects.get(
                id=pk, organization_id=TenantContext.get_current_tenant(), deleted=False
            )
        except Document.DoesNotExist:
            raise ResourceNotFoundException("Document", pk)

    def delete(self, request, pk):
        document = self._get(pk)
        _check_delete_scope(document)
        document.deleted = True
        document.save(update_fields=["deleted"])
        log_action("DELETE_DOCUMENT", "DOCUMENT", document.id, {"title": document.title}, None)
        return api_success()


class DocumentDownloadView(BaseAPIView):
    permission_classes = [HasPermission("SETTINGS_VIEW")]

    def get(self, request, pk):
        try:
            document = Document.objects.get(
                id=pk, organization_id=TenantContext.get_current_tenant(), deleted=False
            )
        except Document.DoesNotExist:
            raise ResourceNotFoundException("Document", pk)

        from django.conf import settings

        relative_path = document.file_url
        media_url = settings.MEDIA_URL
        if relative_path.startswith(media_url):
            relative_path = relative_path[len(media_url):]
        full_path = os.path.join(settings.MEDIA_ROOT, relative_path)

        if not os.path.isfile(full_path):
            raise BusinessException("Arquivo não encontrado no servidor")

        response = FileResponse(open(full_path, "rb"), content_type=document.file_type or "application/octet-stream")
        response["Content-Disposition"] = f'attachment; filename="{document.file_name}"'
        return response
