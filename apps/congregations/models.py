from apps.common.models import BaseModel
from django.db import models


class Congregation(BaseModel):
    church_id = models.BigIntegerField()
    name = models.CharField(max_length=200)
    city = models.CharField(max_length=100, null=True, blank=True)
    state = models.CharField(max_length=2, null=True, blank=True)
    address = models.CharField(max_length=255, null=True, blank=True)
    pastor_id = models.BigIntegerField(null=True, blank=True)
    image_url = models.CharField(max_length=500, null=True, blank=True)
    status = models.CharField(max_length=20, default="ACTIVE")
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)

    class Meta:
        db_table = "congregations"

    def __str__(self):
        return self.name


class CongregationLeader(models.Model):
    """Liderança da Congregação: um Membro existente com um papel (pastor,
    líder de louvor etc.) — feature que o frontend já tem UI pronta
    (`addLeader({member_id, role})`) mas o backend anterior nunca expôs.
    name/avatar_url são derivados do Member na serialização, não guardados
    aqui duplicados."""

    congregation_id = models.BigIntegerField(db_index=True)
    member_id = models.BigIntegerField()
    role = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "congregation_leaders"


class ServiceSchedule(models.Model):
    """Horário de culto/serviço da Congregação — mesma situação que
    CongregationLeader: UI pronta (`addServiceSchedule({day,time,name})`),
    backend anterior nunca implementou."""

    congregation_id = models.BigIntegerField(db_index=True)
    day = models.CharField(max_length=20)
    time = models.CharField(max_length=10)
    name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "service_schedules"
