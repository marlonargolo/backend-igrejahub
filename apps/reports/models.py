from datetime import timedelta

from apps.common.models import BaseModel
from django.db import models
from django.utils import timezone


def default_expires_at():
    return timezone.now() + timedelta(days=7)


class ReportJob(BaseModel):
    STATUS_CHOICES = [
        ("PENDING", "PENDING"),
        ("COMPLETED", "COMPLETED"),
        ("FAILED", "FAILED"),
    ]

    user_id = models.BigIntegerField()
    name = models.CharField(max_length=200)
    type = models.CharField(max_length=50)
    format = models.CharField(max_length=20)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    filters = models.JSONField(null=True, blank=True)
    file_url = models.CharField(max_length=500, null=True, blank=True)
    error_message = models.CharField(max_length=500, null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(default=default_expires_at)

    class Meta:
        db_table = "report_jobs"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name
