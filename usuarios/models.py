from django.contrib.auth.models import AbstractUser
from django.db import models

class Usuario(AbstractUser):
    # Campos extras se quiser personalizar depois
    cpf = models.CharField(max_length=14, blank=True, null=True)
    cnpj = models.CharField(max_length=18, blank=True, null=True)
    tipo_usuario = models.CharField(
        max_length=20,
        choices=[
            ('autor', 'Autor'),
            ('avaliador', 'Avaliador'),
            ('organizador', 'Organizador'),
            ('admin', 'Administrador'),
        ],
        default='autor'
    )

    def __str__(self):
        return self.username
