from apps.common.models import BaseModel
from django.db import models


class Church(BaseModel):
    name = models.CharField(max_length=200)
    city = models.CharField(max_length=100, null=True, blank=True)
    state = models.CharField(max_length=2, null=True, blank=True)
    address = models.CharField(max_length=255, null=True, blank=True)
    zip_code = models.CharField(max_length=10, null=True, blank=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    email = models.CharField(max_length=100, null=True, blank=True)
    cnpj = models.CharField(max_length=20, null=True, blank=True)
    logo_url = models.CharField(max_length=500, null=True, blank=True)
    status = models.CharField(max_length=20, default="ACTIVE")
    pastor_id = models.BigIntegerField(null=True, blank=True)
    plan = models.ForeignKey(
        "plans.Plan", on_delete=models.SET_NULL, null=True, blank=True, db_column="plan_id"
    )
    # Billing: UI pronta no frontend (billing.service.ts), backend anterior
    # nunca expôs nenhum endpoint de assinatura — implementado aqui ligado
    # ao Plan já existente, sem gateway de pagamento real (não existia antes).
    plan_status = models.CharField(
        max_length=20,
        choices=[("TRIAL", "TRIAL"), ("ACTIVE", "ACTIVE"), ("CANCELLED", "CANCELLED"), ("OVERDUE", "OVERDUE")],
        default="TRIAL",
    )
    plan_cancel_at_period_end = models.BooleanField(default=False)

    class Meta:
        db_table = "churches"

    def __str__(self):
        return self.name
