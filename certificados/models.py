from django.db import models
from usuarios.models import Usuario
from artigos.models import Artigo

class Certificado(models.Model):
    TIPO_CERTIFICADO = [
        ('autor', 'Autor'),
        ('avaliador', 'Avaliador'),
        ('participante', 'Participante'),
    ]

    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE)
    artigo = models.ForeignKey(Artigo, on_delete=models.SET_NULL, null=True, blank=True)
    tipo = models.CharField(max_length=20, choices=TIPO_CERTIFICADO)
    data_emissao = models.DateField(auto_now_add=True)
    codigo_validacao = models.CharField(max_length=100, unique=True)
    arquivo_pdf = models.FileField(upload_to='certificados/', null=True, blank=True)

    def __str__(self):
        return f"{self.usuario.username} - {self.get_tipo_display()}"
