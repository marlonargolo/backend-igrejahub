from django.db import models


class AuditLog(models.Model):
    organization_id = models.BigIntegerField()
    church_id = models.BigIntegerField(null=True, blank=True)
    user_id = models.BigIntegerField(null=True, blank=True)
    user_email = models.CharField(max_length=100, null=True, blank=True)
    action = models.CharField(max_length=50)
    entity_type = models.CharField(max_length=50)
    entity_id = models.BigIntegerField(null=True, blank=True)
    # JSONField puro — ao contrário do backend anterior (Hibernate tratava um
    # atributo Object como "já é String JSON" e quebrava com Map; não existe
    # equivalente desse problema aqui, Django serializa normalmente).
    old_values = models.JSONField(null=True, blank=True)
    new_values = models.JSONField(null=True, blank=True)
    ip = models.CharField(max_length=45, null=True, blank=True)
    user_agent = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_logs"
        ordering = ["-created_at"]
