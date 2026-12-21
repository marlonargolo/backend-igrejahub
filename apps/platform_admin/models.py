from django.db import models


class OrganizationSetting(models.Model):
    organization_id = models.BigIntegerField(db_index=True)
    key = models.CharField(max_length=100)
    value = models.JSONField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "organization_settings"
        unique_together = ("organization_id", "key")

    def __str__(self):
        return f"{self.organization_id}:{self.key}"
