from apps.common.models import BaseModel
from django.db import models


class Document(BaseModel):
    church_id = models.BigIntegerField()
    congregation_id = models.BigIntegerField(null=True, blank=True)
    title = models.CharField(max_length=255)
    description = models.CharField(max_length=500, null=True, blank=True)
    file_name = models.CharField(max_length=255)
    file_url = models.CharField(max_length=500)
    file_type = models.CharField(max_length=100, null=True, blank=True)
    file_size = models.BigIntegerField(default=0)
    uploaded_by = models.BigIntegerField(null=True, blank=True)
    deleted = models.BooleanField(default=False)

    class Meta:
        db_table = "documents"

    def __str__(self):
        return self.title
