from .models import ChurchModule, Module


def get_church_modules(church_id):
    """Catálogo de módulos resolvido pra uma Igreja: sem override em
    church_modules, o módulo é considerado habilitado por padrão."""
    modules = list(Module.objects.filter(active=True).order_by("name"))
    overrides = {
        cm.module_id: cm.enabled
        for cm in ChurchModule.objects.filter(church_id=church_id, module__in=modules)
    }
    return [
        {
            "id": m.id,
            "key": m.key,
            "name": m.name,
            "description": m.description,
            "enabled": overrides.get(m.id, True),
        }
        for m in modules
    ]


def get_enabled_module_keys(church_id):
    """Usado por /auth/login e /auth/me — chaves dos módulos habilitados
    para a Igreja do usuário logado. Sem Igreja (ROOT global), sem restrição."""
    if church_id is None:
        return list(Module.objects.filter(active=True).order_by("name").values_list("key", flat=True))
    return [m["key"] for m in get_church_modules(church_id) if m["enabled"]]


def set_church_module(church_id, module_id, enabled):
    ChurchModule.objects.update_or_create(
        church_id=church_id, module_id=module_id, defaults={"enabled": enabled}
    )
