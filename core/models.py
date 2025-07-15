from django.db import models
from django.conf import settings  # Correto: import do AUTH_USER_MODEL

class PessoaFisica(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    nome_completo = models.CharField(max_length=255)  # <-- ADICIONADO
    cpf = models.CharField(max_length=14, unique=True)
    telefone = models.CharField(max_length=15)
    endereco = models.TextField()

    def __str__(self):
        return self.nome_completo or self.user.get_full_name()

class PessoaJuridica(models.Model):
    nome_fantasia = models.CharField(max_length=255)
    razao_social = models.CharField(max_length=255)
    cnpj = models.CharField(max_length=18, unique=True)
    telefone = models.CharField(max_length=15)
    email = models.EmailField()
    endereco = models.TextField()
    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)  # corrigido

    def __str__(self):
        return f"{self.nome_fantasia} ({self.cnpj})"

class PlanoUso(models.Model):
    nome = models.CharField(max_length=100)
    descricao = models.TextField()
    preco = models.DecimalField(max_digits=10, decimal_places=2)
    duracao_dias = models.PositiveIntegerField()
    inclui_pagamentos = models.BooleanField(default=False)
    inclui_avaliacoes = models.BooleanField(default=True)

    def __str__(self):
        return self.nome

class Assinatura(models.Model):
    pessoa_juridica = models.ForeignKey(PessoaJuridica, on_delete=models.CASCADE)
    plano = models.ForeignKey(PlanoUso, on_delete=models.CASCADE)
    data_inicio = models.DateField(auto_now_add=True)
    data_fim = models.DateField(blank=True, null=True)
    ativo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.pessoa_juridica} - {self.plano.nome}"

class Transacao(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)  # corrigido
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    data = models.DateTimeField(auto_now_add=True)
    tipo_pagamento = models.CharField(max_length=20, choices=[('boleto', 'Boleto'), ('pix', 'PIX'), ('credito', 'Cartão de Crédito'), ('debito', 'Cartão de Débito')])
    status = models.CharField(max_length=20, choices=[('pendente', 'Pendente'), ('confirmado', 'Confirmado'), ('cancelado', 'Cancelado')], default='pendente')

    def __str__(self):
        return f"{self.usuario} - {self.valor} - {self.status}"

class NotaFiscal(models.Model):
    transacao = models.OneToOneField(Transacao, on_delete=models.CASCADE)
    nome_emissor = models.CharField(max_length=255)
    cnpj_emissor = models.CharField(max_length=18)
    data_emissao = models.DateField(auto_now_add=True)
    xml = models.TextField(blank=True, null=True)
    pdf = models.FileField(upload_to='notas_fiscais/', blank=True, null=True)

    def __str__(self):
        return f"{self.nome_fantasia} ({self.cnpj})"
