from __future__ import annotations

from datetime import date
from typing import Optional

from django.db.models import Count

from artigos.models import Artigo


def artigos_kpis(
    user=None,
    evento=None,
    start: Optional[date] = None,
    end: Optional[date] = None,
):
    """KPIs simples para o dashboard.

    Este projeto atualmente possui apenas o modelo `Artigo` (sem vínculo com evento/área/avaliações).
    A função mantém as chaves esperadas pelos templates, retornando valores seguros.
    """

    artigos = Artigo.objects.all()

    if start:
        artigos = artigos.filter(data_submissao__date__gte=start)
    if end:
        artigos = artigos.filter(data_submissao__date__lte=end)

    submetidos = artigos.filter(status__in=["pendente", "correcao"]).count()
    em_avaliacao = artigos.filter(status="em_avaliacao").count()
    aprovados = artigos.filter(status="aprovado").count()
    reprovados = artigos.filter(status="rejeitado").count()

    avaliados = artigos.filter(status__in=["aprovado", "rejeitado"]).count()
    pendentes_avaliacao = submetidos + em_avaliacao

    autores_distintos = artigos.values("autor_id").distinct().count()

    return {
        "submetidos": submetidos,
        "em_avaliacao": em_avaliacao,
        "avaliados": avaliados,
        "reprovados": reprovados,
        "aprovados": aprovados,
        "atribuicoes_por_avaliador": [],
        "para_terceiro_avaliador": [],
        "por_area": [],
        "autores_distintos": autores_distintos,
        "autores_sem_inscricao_paga": 0,
        "aprovados_sem_pagamento": 0,
        "pendentes_avaliacao": pendentes_avaliacao,
        "recebidos_por_dia": list(
            artigos.values("data_submissao__date").annotate(total=Count("id")).order_by("data_submissao__date")
        ),
        "avaliadores_por_area": [],
    }
