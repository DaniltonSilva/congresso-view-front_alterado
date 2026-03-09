# /var/www/viewcongresso/eventos/models.py
from django.db import models
from django.conf import settings
from core.models import Congresso as CoreCongresso

class StatusCongresso(models.TextChoices):
    RASCUNHO = "rascunho", "Rascunho"
    PUBLICADO = "publicado", "Publicado"

class StatusSubmissao(models.TextChoices):
    RASCUNHO = "rascunho", "Rascunho"
    APROVADO = "aprovado", "Aprovado"

class Idioma(models.TextChoices):
    PT = "pt", "Português"

class LinhaPesquisa(models.Model):
    congresso = models.ForeignKey(CoreCongresso, on_delete=models.CASCADE)
    titulo = models.CharField(max_length=255)
    slug = models.SlugField(blank=True)
    ordem = models.PositiveIntegerField(default=0)
    ativa = models.BooleanField(default=True)

class SubmissaoArtigo(models.Model):
    congresso = models.ForeignKey(CoreCongresso, on_delete=models.CASCADE)
    titulo = models.CharField(max_length=255)
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    protocolo = models.CharField(max_length=20, blank=True)
    idioma = models.CharField(max_length=10, choices=Idioma.choices, default=Idioma.PT)
    status = models.CharField(max_length=20, choices=StatusSubmissao.choices, default=StatusSubmissao.RASCUNHO)
    criado_em = models.DateTimeField(auto_now_add=True)

class AvaliacaoArtigo(models.Model):
    submissao = models.ForeignKey(SubmissaoArtigo, on_delete=models.CASCADE)
    avaliador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    conflito_interesse = models.BooleanField(default=False)