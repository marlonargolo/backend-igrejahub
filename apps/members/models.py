from apps.common.models import BaseModel
from django.db import models


class Member(BaseModel):
    church_id = models.BigIntegerField()
    congregation_id = models.BigIntegerField(null=True, blank=True)
    name = models.CharField(max_length=200)
    email = models.CharField(max_length=100, null=True, blank=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    rg = models.CharField(max_length=20, null=True, blank=True)
    cpf = models.CharField(max_length=20, null=True, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, null=True, blank=True)
    marital_status = models.CharField(max_length=20, null=True, blank=True)
    profession = models.CharField(max_length=100, null=True, blank=True)
    baptism_date = models.DateField(null=True, blank=True)
    member_since = models.DateField(null=True, blank=True, auto_now_add=False)
    address = models.CharField(max_length=255, null=True, blank=True)
    notes = models.TextField(null=True, blank=True)
    avatar_url = models.CharField(max_length=500, null=True, blank=True)
    cargo = models.CharField(max_length=100, null=True, blank=True)
    funcoes = models.CharField(max_length=255, null=True, blank=True)
    role = models.CharField(max_length=50, null=True, blank=True)
    status = models.CharField(max_length=20, default="ATIVO")
    deleted = models.BooleanField(default=False)

    class Meta:
        db_table = "members"

    def __str__(self):
        return self.name


class MemberTransfer(BaseModel):
    church_id = models.BigIntegerField()
    member_id = models.BigIntegerField()
    from_congregation_id = models.BigIntegerField(null=True, blank=True)
    to_congregation_id = models.BigIntegerField(null=True, blank=True)
    reason = models.CharField(max_length=255, null=True, blank=True)
    transferred_by = models.BigIntegerField(null=True, blank=True)
    transferred_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "member_transfers"
        ordering = ["-transferred_at"]


class MemberDocument(BaseModel):
    DOC_TYPES = [
        ("FICHA", "FICHA"), ("TERMO", "TERMO"), ("RG", "RG"), ("CPF", "CPF"),
        ("COMPROVANTE_RESIDENCIA", "COMPROVANTE_RESIDENCIA"), ("OUTROS", "OUTROS"),
    ]

    member_id = models.BigIntegerField(db_index=True)
    doc_type = models.CharField(max_length=30, choices=DOC_TYPES, default="OUTROS")
    file_name = models.CharField(max_length=255)
    file_url = models.CharField(max_length=500)
    file_type = models.CharField(max_length=100, null=True, blank=True)
    file_size = models.BigIntegerField(default=0)
    uploaded_by = models.BigIntegerField(null=True, blank=True)

    class Meta:
        db_table = "member_documents"
