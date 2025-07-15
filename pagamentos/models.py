from django.db import models
from django.core.exceptions import ValidationError
from usuarios.models import Usuario

TIPO_PAGAMENTO = [
    ('inscricao', 'Inscrição'),
    ('submissao', 'Submissão de Artigo'),
    ('avaliacao', 'Avaliação'),
    ('outro', 'Outro'),
]

STATUS_OPCOES = [
    ('pendente', 'Pendente'),
    ('confirmado', 'Confirmado'),
    ('cancelado', 'Cancelado'),
    ('falha', 'Falha'),
]

TIPO_PAGADOR = [
    ('pf', 'Pessoa Física'),
    ('pj', 'Pessoa Jurídica'),
]

def validar_comprovante(arquivo):
    import os
    ext = os.path.splitext(arquivo.name)[1]
    if not ext.lower() in ['.pdf', '.jpg', '.jpeg', '.png']:
        raise ValidationError('Formato de arquivo não permitido. Use: PDF ou imagem.')
    if arquivo.size > 5 * 1024 * 1024:
        raise ValidationError('Tamanho máximo do arquivo: 5MB.')

class Pagamento(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE)
    tipo_pagador = models.CharField(max_length=2, choices=TIPO_PAGADOR)
    tipo = models.CharField(max_length=20, choices=TIPO_PAGAMENTO)
    valor = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_OPCOES, default='pendente')
    comprovante = models.FileField(
        upload_to='comprovantes/',
        blank=True,
        null=True,
        validators=[validar_comprovante]
    )
    observacoes = models.TextField(blank=True)
    data_pagamento = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-data_pagamento']
        verbose_name = 'Pagamento'
        verbose_name_plural = 'Pagamentos'

    def __str__(self):
        return f"{self.usuario.username} - {self.get_tipo_display()} - {self.valor} R$"

class NotaFiscal(models.Model):
    pagamento = models.OneToOneField(Pagamento, on_delete=models.CASCADE)
    nome_emissor = models.CharField(max_length=255)
    cnpj_emissor = models.CharField(max_length=18)
    data_emissao = models.DateField(auto_now_add=True)
    xml = models.TextField(blank=True, null=True)
    pdf = models.FileField(upload_to='notas_fiscais/', blank=True, null=True)

    def __str__(self):
        return f"NF {self.id} - {self.nome_emissor}"