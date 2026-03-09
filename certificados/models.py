# certificados/models.py
from __future__ import annotations

import uuid
from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models

from artigos.models import Artigo  # ok manter por enquanto


class TipoCertificado(models.TextChoices):
    AUTOR = "autor", "Autor"
    AVALIADOR = "avaliador", "Avaliador"
    PARTICIPANTE = "participante", "Participante"


class Certificado(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="certificados",
    )

    artigo = models.ForeignKey(
        Artigo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="certificados",
    )

    tipo = models.CharField(max_length=20, choices=TipoCertificado.choices)
    data_emissao = models.DateTimeField(auto_now_add=True)

    codigo_validacao = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    arquivo_pdf = models.FileField(
        upload_to="certificados/",
        null=True,
        blank=True,
        validators=[FileExtensionValidator(["pdf"])],
    )

    class Meta:
        ordering = ["-data_emissao"]

    def __str__(self) -> str:
        u = getattr(self.usuario, "email", None) or getattr(self.usuario, "username", "Usuário")
        return f"{u} - {self.get_tipo_display()}"