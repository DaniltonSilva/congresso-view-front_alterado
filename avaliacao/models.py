
from django.db import models
from django.conf import settings
from artigos.models import Artigo

class Avaliacao(models.Model):
    artigo = models.ForeignKey(Artigo, on_delete=models.CASCADE, related_name='avaliacoes')
    avaliador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    nota = models.DecimalField(max_digits=4, decimal_places=2)
    comentario = models.TextField()
    data_avaliacao = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('artigo', 'avaliador')

    def __str__(self):
        return f"Avaliação de {self.artigo.titulo} por {self.avaliador.username}"
