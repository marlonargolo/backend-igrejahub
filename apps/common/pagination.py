"""
Paginação explícita, chamada por view (igual ao padrão do backend anterior:
cada controller montava um PaginatedResponse manualmente). O query param
`page` é 0-indexed (mesma convenção do Spring Pageable usada pelo frontend:
`?page=0&size=20`), mas o `meta.page` da resposta é 1-indexed.
"""

from django.core.paginator import EmptyPage, Paginator


def paginate(request, queryset, serializer_class, context=None, default_size=20, max_size=200):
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

    serializer = serializer_class(items, many=True, context=context or {})
    return {
        "data": serializer.data,
        "meta": {
            "page": page_number,
            "pageSize": size,
            "total": total,
            "totalPages": total_pages,
        },
    }
