# core/analytics.py
from __future__ import annotations
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional

from django.db.models import Count, Sum, Q, F
from django.utils.timezone import make_aware

from core.models import Assinatura, PlanoUso, Transacao

def _range(start: Optional[date], end: Optional[date]):
    """Retorna (dt_inicio, dt_fim_exclusivo) com tz-aware para usar no ORM."""
    if start and not isinstance(start, datetime):
        start = datetime.combine(start, datetime.min.time())
    if end and not isinstance(end, datetime):
        # fim exclusivo para facilitar filtros
        end = datetime.combine(end + timedelta(days=1), datetime.min.time())
    if start and start.tzinfo is None:
        start = make_aware(start)
    if end and end.tzinfo is None:
        end = make_aware(end)
    return start, end

def assinaturas_kpis(start: Optional[date]=None, end: Optional[date]=None):
    """KPIs gerais de assinaturas (ativas, expirando, grátis etc.)."""
    hoje = date.today()
    qs = Assinatura.objects.select_related("plano")
    # por período de início (você pode trocar para data_fim conforme a leitura do seu negócio)
    if start or end:
        s, e = _range(start, end)
        if s: qs = qs.filter(data_inicio__gte=s)
        if e: qs = qs.filter(data_inicio__lt=e)

    total = qs.count()
    ativas = qs.filter(ativo=True).count()
    expirando_7 = qs.filter(ativo=True, data_fim__isnull=False, data_fim__gt=hoje, data_fim__lte=hoje + timedelta(days=7)).count()
    expirando_30 = qs.filter(ativo=True, data_fim__isnull=False, data_fim__gt=hoje, data_fim__lte=hoje + timedelta(days=30)).count()
    sem_data_fim = qs.filter(data_fim__isnull=True).count()

    # planos grátis = preco == 0
    gratuitos = qs.filter(plano__preco=Decimal("0")).count()

    return {
        "total": total,
        "ativas": ativas,
        "expirando_7": expirando_7,
        "expirando_30": expirando_30,
        "sem_data_fim": sem_data_fim,
        "gratuitas": gratuitos,
    }

def financeiros_kpis(start: Optional[date]=None, end: Optional[date]=None):
    """Totais financeiros por método de pagamento e status."""
    qs = Transacao.objects.all()
    if start or end:
        s, e = _range(start, end)
        if s: qs = qs.filter(data__gte=s)
        if e: qs = qs.filter(data__lt=e)

    total_bruto = qs.aggregate(v=Sum("valor"))["v"] or Decimal("0")
    confirmadas = qs.filter(status="confirmado")
    total_confirmado = confirmadas.aggregate(v=Sum("valor"))["v"] or Decimal("0")

    por_metodo = (
        confirmadas
        .values("tipo_pagamento")
        .annotate(total=Sum("valor"), qtd=Count("id"))
        .order_by("-total")
    )
    # quebra específica pedida
    total_pix = confirmadas.filter(tipo_pagamento="pix").aggregate(v=Sum("valor"))["v"] or Decimal("0")
    total_credito = confirmadas.filter(tipo_pagamento="credito").aggregate(v=Sum("valor"))["v"] or Decimal("0")
    total_boleto = confirmadas.filter(tipo_pagamento="boleto").aggregate(v=Sum("valor"))["v"] or Decimal("0")
    total_debito = confirmadas.filter(tipo_pagamento="debito").aggregate(v=Sum("valor"))["v"] or Decimal("0")

    return {
        "total_bruto": total_bruto,
        "total_confirmado": total_confirmado,
        "por_metodo": list(por_metodo),
        "pix": total_pix,
        "credito": total_credito,
        "boleto": total_boleto,
        "debito": total_debito,
        "qtd_confirmadas": confirmadas.count(),
        "qtd_todas": qs.count(),
    }
