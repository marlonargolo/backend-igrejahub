from apps.audit.services import log_action

from .models import OrganizationSetting


def get_org_settings(organization_id):
    return {s.key: s.value for s in OrganizationSetting.objects.filter(organization_id=organization_id)}


def set_org_setting(organization_id, key, value):
    existing = OrganizationSetting.objects.filter(organization_id=organization_id, key=key).first()
    old_value = existing.value if existing else None
    setting, _ = OrganizationSetting.objects.update_or_create(
        organization_id=organization_id, key=key, defaults={"value": value}
    )
    log_action(
        "UPDATE_GLOBAL_SETTING", "ORGANIZATION_SETTING", setting.id,
        {"value": old_value}, {"value": value},
    )
    return setting.value
