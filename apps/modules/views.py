from apps.audit.services import log_action
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.views import BaseAPIView

from .models import Module
from .serializers import ModuleDto
from .services import get_church_modules, set_church_module


class ModuleCatalogView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request):
        modules = Module.objects.filter(active=True).order_by("name")
        data = [
            {"id": m.id, "key": m.key, "name": m.name, "description": m.description, "enabled": True}
            for m in modules
        ]
        return api_success(ModuleDto(data, many=True).data)


class ChurchModulesView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request, pk):
        return api_success(ModuleDto(get_church_modules(pk), many=True).data)


class ChurchModuleToggleView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def patch(self, request, pk, module_id):
        enabled = bool(request.data.get("enabled"))
        set_church_module(pk, module_id, enabled)
        log_action("SET_CHURCH_MODULE", "CHURCH_MODULE", module_id, None, {"churchId": pk, "enabled": enabled})
        return api_success()
