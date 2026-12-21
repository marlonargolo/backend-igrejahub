from apps.common.models import BaseModel
from django.db import models


class AssetCategory(BaseModel):
    name = models.CharField(max_length=200)
    description = models.CharField(max_length=500, null=True, blank=True)
    parent = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="children"
    )
    depreciation_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    useful_life_years = models.IntegerField(null=True, blank=True)
    active = models.BooleanField(default=True)
    system = models.BooleanField(default=False)

    class Meta:
        db_table = "asset_categories"

    def __str__(self):
        return self.name


class Asset(BaseModel):
    STATUS_CHOICES = [
        ("ACTIVE", "ACTIVE"),
        ("MAINTENANCE", "MAINTENANCE"),
        ("WRITTEN_OFF", "WRITTEN_OFF"),
    ]

    church_id = models.BigIntegerField()
    congregation_id = models.BigIntegerField(null=True, blank=True)
    code = models.CharField(max_length=50, null=True, blank=True)
    description = models.CharField(max_length=500)
    category = models.ForeignKey(
        AssetCategory, on_delete=models.PROTECT, related_name="assets", db_column="category_id"
    )
    original_value_cents = models.BigIntegerField()
    current_value_cents = models.BigIntegerField()
    acquisition_date = models.DateField()
    location = models.CharField(max_length=255, null=True, blank=True)
    responsible_member_id = models.BigIntegerField(null=True, blank=True)
    responsible_user_id = models.BigIntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="ACTIVE")
    notes = models.TextField(null=True, blank=True)
    serial_number = models.CharField(max_length=100, null=True, blank=True)
    manufacturer = models.CharField(max_length=100, null=True, blank=True)
    model = models.CharField(max_length=100, null=True, blank=True)
    warranty_end_date = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "assets"

    def __str__(self):
        return self.description
