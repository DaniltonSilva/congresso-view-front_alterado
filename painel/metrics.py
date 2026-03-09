# painel/metrics.py
from __future__ import annotations
from django.utils import timezone
from django.db.models import Q

# Apps existentes no seu projeto
from artigos.models import Artigo
from avaliacao.models import Avaliacao

def metrics_congresso(congresso):
    """
    Retorna contadores para o dashboard do congresso/evento.
    Funciona mesmo que o Artigo aponte para FK 'evento' OU 'congresso'
    (ou ainda via Submissao -> congresso).
    """
    hoje = timezone.now().date()

    # filtros de artigos robustos (cobre diferentes FKs que você possa ter)
    artigos_q = Q(congresso=congresso) | Q(evento=congresso) | Q(submissao__congresso=congresso)

    data = {
        # Se seus related_names forem diferentes, ajuste:
        "areas": getattr(congresso, "linhas", None).count() if hasattr(congresso, "linhas") else 0,
        "palestrantes": getattr(congresso, "palestrantes", None).count() if hasattr(congresso, "palestrantes") else 0,
        "atividades": getattr(congresso, "atividades", None).count() if hasattr(congresso, "atividades") else 0,

        "artigos_total": Artigo.objects.filter(artigos_q).count(),
        "artigos_submetidos_hoje": Artigo.objects.filter(artigos_q, criado_em__date=hoje).count(),
        "artigos_em_avaliacao": Artigo.objects.filter(artigos_q, status="em_avaliacao").count(),
        "artigos_aprovados": Artigo.objects.filter(artigos_q, status="aprovado").count(),
        "artigos_reprovados": Artigo.objects.filter(artigos_q, status="reprovado").count(),

        # avaliadores (se você tem membership/roles ligados ao congresso, ajuste os related_names)
        "avaliadores": getattr(congresso, "membros", None).filter(papel="avaliador").count()
                       if hasattr(congresso, "membros") else 0,
        "avaliadores_ativos": getattr(congresso, "membros", None).filter(
            papel="avaliador", area__ativa=True
        ).count() if hasattr(congresso, "membros") else 0,
    }
    return data
