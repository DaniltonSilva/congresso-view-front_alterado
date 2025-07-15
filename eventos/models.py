#app: eventos
# Este arquivo models.py estrutura os modelos principais para gestão de eventos (congressos), linhas temáticas e submissões

from django.db import models
from django.conf import settings
from core.models import PessoaFisica, PessoaJuridica

class Congresso(models.Model):
    nome = models.CharField(max_length=255)
    descricao = models.TextField()
    data_inicio = models.DateField()
    data_fim = models.DateField()
    organizador = models.ForeignKey(PessoaJuridica, on_delete=models.CASCADE)
    ativo = models.BooleanField(default=True)

    def __str__(self):
        return self.nome

class LinhaPesquisa(models.Model):
    congresso = models.ForeignKey(Congresso, on_delete=models.CASCADE, related_name='linhas')
    titulo = models.CharField(max_length=255)
    descricao = models.TextField(blank=True)
    lider = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"{self.congresso.nome} - {self.titulo}"

class SubmissaoArtigo(models.Model):
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    congresso = models.ForeignKey(Congresso, on_delete=models.CASCADE)
    linha_pesquisa = models.ForeignKey(LinhaPesquisa, on_delete=models.SET_NULL, null=True)
    titulo = models.CharField(max_length=255)
    resumo = models.TextField()
    arquivo_pdf = models.FileField(upload_to='submissoes/')
    status = models.CharField(
        max_length=20,
        choices=[
            ('rascunho', 'Rascunho'),
            ('submetido', 'Submetido'),
            ('em_avaliacao', 'Em Avaliação'),
            ('aprovado', 'Aprovado'),
            ('reprovado', 'Reprovado')
        ],
        default='rascunho'
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.titulo} ({self.status})"

class AvaliacaoArtigo(models.Model):
    submissao = models.ForeignKey(SubmissaoArtigo, on_delete=models.CASCADE)
    avaliador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    nota = models.DecimalField(max_digits=5, decimal_places=2)
    parecer = models.TextField()
    data_avaliacao = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Avaliação de {self.submissao.titulo} por {self.avaliador}"
