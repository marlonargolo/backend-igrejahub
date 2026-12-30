import os
import uuid

from django.conf import settings

from apps.common.security import SecurityUtils
from apps.common.tenant import TenantContext

from .models import Document


def get_documents_queryset(organization_id):
    qs = Document.objects.filter(organization_id=organization_id, deleted=False)

    if SecurityUtils.can_view_all():
        return qs

    congregation_id = TenantContext.get_current_congregation_id()
    if congregation_id is not None:
        return qs.filter(congregation_id=congregation_id)

    if TenantContext.is_main_church_access_denied():
        return qs.none()

    church_id = SecurityUtils.get_effective_church_id()
    if church_id is None:
        return qs.none()
    return qs.filter(church_id=church_id)


def save_uploaded_file(uploaded_file):
    """Grava o arquivo em MEDIA_ROOT/documents/{uuid}.{ext} e devolve
    (file_name, file_url, file_size, content_type)."""
    original_name = uploaded_file.name or ""
    _, ext = os.path.splitext(original_name)
    stored_name = f"{uuid.uuid4()}{ext}"

    documents_dir = os.path.join(settings.MEDIA_ROOT, "documents")
    os.makedirs(documents_dir, exist_ok=True)
    full_path = os.path.join(documents_dir, stored_name)

    with open(full_path, "wb") as destination:
        for chunk in uploaded_file.chunks():
            destination.write(chunk)

    file_url = f"{settings.MEDIA_URL}documents/{stored_name}"
    return original_name, file_url, uploaded_file.size, uploaded_file.content_type
