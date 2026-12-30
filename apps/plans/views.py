from apps.audit.services import log_action
from apps.common.exceptions import ResourceNotFoundException
from apps.common.permissions import HasPermission
from apps.common.responses import api_success
from apps.common.tenant import TenantContext
from apps.common.views import BaseAPIView

from .models import Plan
from .serializers import CreatePlanSerializer, PlanDto, UpdatePlanSerializer

_FIELD_MAP = {
    "name": "name", "description": "description", "price": "price",
    "maxUsers": "max_users", "maxCongregations": "max_congregations", "maxMembers": "max_members",
    "features": "features", "active": "active", "system": "system",
}


def _get_plan(pk):
    try:
        return Plan.objects.get(id=pk)
    except Plan.DoesNotExist:
        raise ResourceNotFoundException("Plan", pk)


class PlanListView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request):
        plans = Plan.objects.filter(active=True).order_by("name")
        return api_success(PlanDto(plans, many=True).data)

    def post(self, request):
        serializer = CreatePlanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        plan = Plan.objects.create(
            organization_id=TenantContext.get_current_tenant() or 1,
            name=data["name"],
            description=data.get("description"),
            price=data.get("price", 0),
            max_users=data.get("maxUsers", 0),
            max_congregations=data.get("maxCongregations", 0),
            max_members=data.get("maxMembers", 0),
            features=data.get("features"),
            active=data.get("active", True),
            system=data.get("system", False),
        )
        log_action("CREATE_PLAN", "PLAN", plan.id, None, {"name": plan.name})
        return api_success(PlanDto(plan).data)


class PlanDetailView(BaseAPIView):
    permission_classes = [HasPermission("ROOT_ACCESS")]

    def get(self, request, pk):
        return api_success(PlanDto(_get_plan(pk)).data)

    def put(self, request, pk):
        plan = _get_plan(pk)
        serializer = UpdatePlanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        for field, attr in _FIELD_MAP.items():
            if field in serializer.validated_data:
                setattr(plan, attr, serializer.validated_data[field])
        plan.save()
        log_action("UPDATE_PLAN", "PLAN", plan.id, None, {"name": plan.name})
        return api_success(PlanDto(plan).data)

    def delete(self, request, pk):
        plan = _get_plan(pk)
        plan.active = False
        plan.save(update_fields=["active"])
        log_action("DELETE_PLAN", "PLAN", plan.id, None, None)
        return api_success()
