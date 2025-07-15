
from django.db import models
from django.conf import settings

class Norma(models.TextChoices):
    ABNT = 'ABNT', 'ABNT'
    APA = 'APA', 'APA'

class Artigo(models.Model):
    titulo = models.CharField(max_length=255)
    resumo = models.TextField()
    norma = models.CharField(max_length=10, choices=Norma.choices, default=Norma.ABNT)
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    arquivo_pdf = models.FileField(upload_to='artigos_pdfs/', blank=True, null=True)
    data_submissao = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ('pendente', 'Pendente'),
            ('em_avaliacao', 'Em Avaliação'),
            ('aprovado', 'Aprovado'),
            ('rejeitado', 'Rejeitado'),
            ('correcao', 'Correção Solicitada')
        ],
        default='pendente'
    )

    def __str__(self):
        return self.titulo
