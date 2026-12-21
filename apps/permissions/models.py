from django.db import models


class Permission(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=255, null=True, blank=True)
    category = models.CharField(max_length=50, null=True, blank=True)
    active = models.BooleanField(default=True)
    system = models.BooleanField(default=False)

    class Meta:
        db_table = "permissions"

    def __str__(self):
        return self.name
