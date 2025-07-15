
from rest_framework import serializers
from .models import Artigo

class ArtigoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Artigo
        fields = [
            'id', 'autor', 'titulo', 'titulo_en', 'resumo', 'resumo_en',
            'palavras_chave_pt', 'palavras_chave_en', 'introducao',
            'referencial_teorico', 'metodologia', 'analise_dados',
            'conclusao', 'referencias', 'norma', 'idioma', 'arquivo_pdf',
            'status', 'data_submissao'
        ]
