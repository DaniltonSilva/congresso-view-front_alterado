# pagamentos/models.py
from django.db import models
from django.core.exceptions import ValidationError
from usuarios.models import Usuario


# -----------------------------
# Choices como Enums
# -----------------------------
class TipoPagador(models.TextChoices):
    PF = "pf", "Pessoa Física"
    PJ = "pj", "Pessoa Jurídica"


class TipoPagamento(models.TextChoices):
    INSCRICAO = "inscricao", "Inscrição"
    SUBMISSAO = "submissao", "Submissão de Artigo"
    AVALIACAO = "avaliacao", "Avaliação"
    OUTRO = "outro", "Outro"


class StatusPagamento(models.TextChoices):
    PENDENTE = "pendente", "Pendente"
    CONFIRMADO = "confirmado", "Confirmado"
    CANCELADO = "cancelado", "Cancelado"
    FALHA = "falha", "Falha"


# ---- Apelidos p/ compatibilidade com código legado ----
TIPO_PAGADOR = TipoPagador.choices
TIPO_PAGAMENTO = TipoPagamento.choices
STATUS_OPCOES = StatusPagamento.choices


# -----------------------------
# Validadores
# -----------------------------
def validar_comprovante(arquivo):
    import os
    ext = os.path.splitext(arquivo.name)[1].lower()
    if ext not in {".pdf", ".jpg", ".jpeg", ".png"}:
        raise ValidationError("Formato de arquivo não permitido. Use: PDF ou imagem.")
    if arquivo.size > 5 * 1024 * 1024:
        raise ValidationError("Tamanho máximo do arquivo: 5MB.")


# -----------------------------
# Modelos
# -----------------------------
class Pagamento(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE)

    # default evita o prompt “non-nullable field...”
    tipo_pagador = models.CharField(
        max_length=2, choices=TipoPagador.choices, default=TipoPagador.PF
    )
    tipo = models.CharField(max_length=20, choices=TipoPagamento.choices)
    valor = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(
        max_length=20, choices=StatusPagamento.choices, default=StatusPagamento.PENDENTE
    )
    comprovante = models.FileField(
        upload_to="comprovantes/", blank=True, null=True, validators=[validar_comprovante]
    )
    observacoes = models.TextField(blank=True)
    data_pagamento = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-data_pagamento"]
        verbose_name = "Pagamento"
        verbose_name_plural = "Pagamentos"

    def __str__(self):
        return f"{self.usuario} - {self.get_tipo_display()} - R$ {self.valor}"


class NotaFiscal(models.Model):
    pagamento = models.OneToOneField(Pagamento, on_delete=models.CASCADE)
    nome_emissor = models.CharField(max_length=255)
    cnpj_emissor = models.CharField(max_length=18)
    data_emissao = models.DateField(auto_now_add=True)
    xml = models.TextField(blank=True, null=True)
    pdf = models.FileField(upload_to="notas_fiscais/", blank=True, null=True)

    def __str__(self):
        return f"NF {self.id} - {self.nome_emissor}"
