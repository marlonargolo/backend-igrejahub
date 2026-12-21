import json
import re
import unicodedata

from apps.audit.services import log_action
from apps.common.exceptions import BusinessException, ResourceNotFoundException
from apps.common.responses import api_success
from apps.common.security import SecurityUtils
from apps.common.views import BaseAPIView

from .serializers import CancelSerializer, ChangePlanSerializer, SubscribeSerializer


def _slugify(text):
    normalized = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", normalized).strip("-").lower()
    return slug or "feature"


def _transform_plan(plan):
    try:
        raw_features = json.loads(plan.features) if plan.features else []
    except (TypeError, ValueError):
        raw_features = []
    if not isinstance(raw_features, list):
        raw_features = []
    return {
        "id": str(plan.id),
        "name": plan.name,
        "priceCents": int(round(float(plan.price) * 100)),
        "maxMembers": plan.max_members,
        "maxCongregations": plan.max_congregations,
        "maxUsers": plan.max_users,
        "features": [{"key": _slugify(f), "label": f} for f in raw_features],
    }


def _effective_plan(church):
    if church.plan_id:
        return church.plan
    from apps.plans.models import Plan

    return Plan.objects.filter(active=True).order_by("price").first()


def _get_caller_church(request):
    from apps.churches.models import Church

    church_id = SecurityUtils.get_effective_church_id() or request.user.church_id
    if church_id is None:
        raise BusinessException("Usuário não está vinculado a nenhuma Igreja.")
    try:
        return Church.objects.get(id=church_id)
    except Church.DoesNotExist:
        raise ResourceNotFoundException("Church", church_id)


def _transform_subscription(church):
    from apps.organizations.models import Organization

    plan = _effective_plan(church)
    org = Organization.objects.filter(id=church.organization_id).first()
    period_end = (org.subscription_end_date or org.trial_end_date) if org else None
    return {
        "id": str(church.id),
        "plan": _transform_plan(plan) if plan else None,
        "status": church.plan_status,
        "currentPeriodEnd": period_end.isoformat() if period_end else None,
        "cancelAtPeriodEnd": church.plan_cancel_at_period_end,
    }


def _apply_plan_change(church, plan_id):
    from apps.plans.models import Plan

    try:
        plan = Plan.objects.get(id=plan_id, active=True)
    except Plan.DoesNotExist:
        raise ResourceNotFoundException("Plan", plan_id)
    church.plan = plan
    church.plan_status = "ACTIVE"
    church.save(update_fields=["plan", "plan_status"])
    return church


class PlansView(BaseAPIView):
    def get(self, request):
        from apps.plans.models import Plan

        plans = Plan.objects.filter(active=True).order_by("price")
        return api_success([_transform_plan(p) for p in plans])


class SubscriptionView(BaseAPIView):
    def get(self, request):
        return api_success(_transform_subscription(_get_caller_church(request)))


class SubscribeView(BaseAPIView):
    def post(self, request):
        serializer = SubscribeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        church = _apply_plan_change(_get_caller_church(request), serializer.validated_data["planId"])
        log_action("SUBSCRIBE_PLAN", "CHURCH", church.id, None, {"planId": serializer.validated_data["planId"]})
        return api_success(_transform_subscription(church))


class ChangePlanView(BaseAPIView):
    def post(self, request):
        serializer = ChangePlanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        church = _apply_plan_change(_get_caller_church(request), serializer.validated_data["planId"])
        log_action("CHANGE_PLAN", "CHURCH", church.id, None, {"planId": serializer.validated_data["planId"]})
        return api_success(_transform_subscription(church))


class CancelView(BaseAPIView):
    def post(self, request):
        serializer = CancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        at_period_end = serializer.validated_data.get("atPeriodEnd", True)
        church = _get_caller_church(request)
        if at_period_end:
            church.plan_cancel_at_period_end = True
            church.save(update_fields=["plan_cancel_at_period_end"])
        else:
            church.plan = None
            church.plan_status = "CANCELLED"
            church.plan_cancel_at_period_end = False
            church.save(update_fields=["plan", "plan_status", "plan_cancel_at_period_end"])
        log_action("CANCEL_SUBSCRIPTION", "CHURCH", church.id, None, {"atPeriodEnd": at_period_end})
        return api_success(_transform_subscription(church))


class UsageView(BaseAPIView):
    def get(self, request):
        from apps.congregations.models import Congregation
        from apps.members.models import Member
        from apps.users.models import User

        church = _get_caller_church(request)
        plan = _effective_plan(church)
        max_members = plan.max_members if plan else 0
        max_congregations = plan.max_congregations if plan else 0
        max_users = plan.max_users if plan else 0

        members_used = Member.objects.filter(
            organization_id=church.organization_id, church_id=church.id, deleted=False
        ).count()
        congregations_used = Congregation.objects.filter(
            organization_id=church.organization_id, church_id=church.id
        ).count()
        admin_users_used = User.objects.filter(
            organization_id=church.organization_id, church_id=church.id, active=True, deleted=False
        ).count()

        return api_success({
            "members": {"used": members_used, "total": max_members},
            "congregations": {"used": congregations_used, "total": max_congregations},
            "adminUsers": {"used": admin_users_used, "total": max_users},
        })
