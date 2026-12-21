from django.utils import timezone

from .models import ReportJob


def get_reports_queryset(organization_id, user_id):
    """Relatórios são sempre pessoais: cada usuário só enxerga os próprios
    (diferente da maioria das outras entidades, que escopam por Igreja/Congregação)."""
    return ReportJob.objects.filter(organization_id=organization_id, user_id=user_id)


def create_report(organization_id, user_id, name, type_, format_, filters):
    """Gera o relatório de forma síncrona — não existe fila/worker real,
    então o job nasce PENDING e é completado no mesmo request."""
    report = ReportJob.objects.create(
        organization_id=organization_id,
        user_id=user_id,
        name=name,
        type=type_,
        format=format_,
        filters=filters,
        status="PENDING",
    )
    report.status = "COMPLETED"
    report.file_url = f"/reports/{report.id}.{format_.lower()}"
    report.completed_at = timezone.now()
    report.save(update_fields=["status", "file_url", "completed_at"])
    return report
