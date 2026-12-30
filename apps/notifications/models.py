from apps.common.models import BaseModel
from django.db import models


class Notification(BaseModel):
    church_id = models.BigIntegerField(null=True, blank=True)
    user_id = models.BigIntegerField()
    title = models.CharField(max_length=200)
    body = models.TextField()
    type = models.CharField(max_length=30, default="INFO")
    read = models.BooleanField(default=False)
    link = models.CharField(max_length=500, null=True, blank=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
