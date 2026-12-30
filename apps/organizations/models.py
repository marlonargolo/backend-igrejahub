from django.db import models


class Organization(models.Model):
    name = models.CharField(max_length=200)
    legal_name = models.CharField(max_length=200, null=True, blank=True)
    cnpj = models.CharField(max_length=20, null=True, blank=True)
    email = models.CharField(max_length=100, null=True, blank=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    address = models.CharField(max_length=255, null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)
    state = models.CharField(max_length=2, null=True, blank=True)
    zip_code = models.CharField(max_length=10, null=True, blank=True)
    country = models.CharField(max_length=2, default="BR")
    logo_url = models.CharField(max_length=500, null=True, blank=True)
    plan = models.CharField(max_length=20, default="FREE")
    active = models.BooleanField(default=True)
    trial_end_date = models.DateField(null=True, blank=True)
    subscription_end_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "organizations"

    def __str__(self):
        return self.name
