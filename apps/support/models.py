from apps.common.models import BaseModel
from django.db import models


class SupportTicket(BaseModel):
    user_id = models.BigIntegerField()
    church_id = models.BigIntegerField(null=True, blank=True)
    title = models.CharField(max_length=255)
    category = models.CharField(max_length=100)
    priority = models.CharField(max_length=20, null=True, blank=True)
    status = models.CharField(max_length=20, default="ABERTO")

    class Meta:
        db_table = "support_tickets"

    def __str__(self):
        return self.title


class SupportMessage(models.Model):
    ticket = models.ForeignKey(
        SupportTicket, on_delete=models.CASCADE, related_name="messages", db_column="ticket_id"
    )
    autor = models.CharField(max_length=200)
    texto = models.TextField()
    tipo = models.CharField(max_length=20)
    data_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "support_messages"
        ordering = ["data_hora"]
