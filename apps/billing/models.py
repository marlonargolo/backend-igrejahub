from django.db import models  # noqa: F401

# Sem modelos próprios: billing é uma camada fina sobre Plan (apps.plans) e os
# campos de assinatura já existentes em Church (plan, plan_status,
# plan_cancel_at_period_end) e em Organization (trial_end_date,
# subscription_end_date). Não existe gateway de pagamento real.
