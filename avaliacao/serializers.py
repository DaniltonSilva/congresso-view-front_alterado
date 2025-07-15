
from rest_framework import serializers
from .models import Avaliacao

class AvaliacaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Avaliacao
        fields = [
            'id', 'artigo', 'avaliador', 'data_avaliacao',
            'criterio_clareza_objetivos', 'criterio_redacao_estrutura',
            'criterio_originalidade', 'criterio_revisao_literatura',
            'criterio_consistencia_teorica', 'criterio_metodologia',
            'criterio_analise_dados', 'criterio_conclusoes',
            'criterio_contribuicao_tematica', 'criterio_contribuicao_teorica',
            'decisao_final', 'comentario_final'
        ]
