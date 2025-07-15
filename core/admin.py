from django.contrib import admin
from .models import (
    PessoaFisica,
    PessoaJuridica,
    PlanoUso,
    Assinatura,
    Transacao,
    NotaFiscal
)

@admin.register(PessoaFisica)
class PessoaFisicaAdmin(admin.ModelAdmin):
    list_display = ("user", "cpf", "telefone")
    search_fields = ("user__username", "cpf", "telefone")

@admin.register(PessoaJuridica)
class PessoaJuridicaAdmin(admin.ModelAdmin):
    list_display = ("nome_fantasia", "razao_social", "cnpj", "email", "responsavel")
    search_fields = ("nome_fantasia", "razao_social", "cnpj", "email")
    list_filter = ("responsavel",)

@admin.register(PlanoUso)
class PlanoUsoAdmin(admin.ModelAdmin):
    list_display = ("nome", "preco", "duracao_dias", "inclui_pagamentos", "inclui_avaliacoes")
    search_fields = ("nome",)

@admin.register(Assinatura)
class AssinaturaAdmin(admin.ModelAdmin):
    list_display = ("pessoa_juridica", "plano", "data_inicio", "data_fim", "ativo")
    list_filter = ("ativo", "data_inicio", "data_fim")

@admin.register(Transacao)
class TransacaoAdmin(admin.ModelAdmin):
    list_display = ("usuario", "valor", "tipo_pagamento", "status", "data")
    list_filter = ("tipo_pagamento", "status", "data")
    search_fields = ("usuario__username", "valor")

@admin.register(NotaFiscal)
class NotaFiscalAdmin(admin.ModelAdmin):
    list_display = ("transacao", "nome_emissor", "data_emissao")
    readonly_fields = ("data_emissao",)
    search_fields = ("nome_emissor", "cnpj_emissor")