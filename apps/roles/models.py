from django.db import models


class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=255, null=True, blank=True)
    active = models.BooleanField(default=True)
    system = models.BooleanField(default=False)
    permissions = models.ManyToManyField(
        "permissions.Permission", related_name="roles", through="RolePermission", blank=True
    )

    class Meta:
        db_table = "roles"

    def __str__(self):
        return self.name


class RolePermission(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, db_column="role_id")
    permission = models.ForeignKey(
        "permissions.Permission", on_delete=models.CASCADE, db_column="permission_id"
    )

    class Meta:
        db_table = "role_permissions"
        unique_together = ("role", "permission")
