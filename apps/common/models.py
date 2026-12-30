from django.db import models


class BaseModel(models.Model):
    """Equivalente ao BaseEntity do backend anterior: toda entidade de negócio
    pertence a uma Organization e tem created_at/updated_at automáticos."""

    organization_id = models.BigIntegerField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
