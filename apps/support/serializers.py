from rest_framework import serializers

from .models import SupportMessage, SupportTicket


class SupportMessageDto(serializers.ModelSerializer):
    dataHora = serializers.DateTimeField(source="data_hora")

    class Meta:
        model = SupportMessage
        fields = ["id", "autor", "texto", "tipo", "dataHora"]


class SupportTicketDto(serializers.ModelSerializer):
    """Contrato real do frontend (support.service.ts::SupportTicket): a
    chave é `titulo`, não `title` (o campo do model continua `title`)."""

    organizationId = serializers.IntegerField(source="organization_id")
    userId = serializers.IntegerField(source="user_id")
    userEmail = serializers.SerializerMethodField()
    userName = serializers.SerializerMethodField()
    churchId = serializers.IntegerField(source="church_id", allow_null=True, required=False)
    churchName = serializers.SerializerMethodField()
    titulo = serializers.CharField(source="title")
    criadoEm = serializers.DateTimeField(source="created_at")
    mensagens = serializers.SerializerMethodField()

    class Meta:
        model = SupportTicket
        fields = [
            "id", "organizationId", "userId", "userEmail", "userName", "churchId",
            "churchName", "titulo", "category", "priority", "status", "criadoEm", "mensagens",
        ]

    def get_userEmail(self, obj):
        from apps.users.models import User

        return User.objects.filter(id=obj.user_id).values_list("email", flat=True).first()

    def get_userName(self, obj):
        from apps.users.models import User

        return User.objects.filter(id=obj.user_id).values_list("name", flat=True).first()

    def get_churchName(self, obj):
        if not obj.church_id:
            return None
        from apps.churches.models import Church

        return Church.objects.filter(id=obj.church_id).values_list("name", flat=True).first()

    def get_mensagens(self, obj):
        return SupportMessageDto(obj.messages.all(), many=True).data


class CreateSupportTicketSerializer(serializers.Serializer):
    title = serializers.CharField(error_messages={"required": "Título é obrigatório"})
    category = serializers.CharField(error_messages={"required": "Categoria é obrigatória"})
    priority = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    descricao = serializers.CharField(error_messages={"required": "Descrição é obrigatória"})


class AddSupportMessageSerializer(serializers.Serializer):
    message = serializers.CharField(error_messages={"required": "Mensagem é obrigatória"})
