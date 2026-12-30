from django.db import models


class Module(models.Model):
    key = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255, null=True, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "modules"
        ordering = ["name"]

    def __str__(self):
        return self.key


class ChurchModule(models.Model):
    church_id = models.BigIntegerField()
    module = models.ForeignKey(Module, on_delete=models.CASCADE, db_column="module_id")
    enabled = models.BooleanField(default=True)

    class Meta:
        db_table = "church_modules"
        unique_together = ("church_id", "module")
