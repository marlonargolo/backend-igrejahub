from django.db import models


class Plan(models.Model):
    organization_id = models.BigIntegerField(default=1)
    name = models.CharField(max_length=50)
    description = models.CharField(max_length=255, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_users = models.IntegerField(default=0)
    max_congregations = models.IntegerField(default=0)
    max_members = models.IntegerField(default=0)
    features = models.TextField(null=True, blank=True)
    active = models.BooleanField(default=True)
    system = models.BooleanField(default=False)

    class Meta:
        db_table = "plans"

    def __str__(self):
        return self.name
