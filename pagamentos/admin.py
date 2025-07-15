from django.contrib import admin
from .models import Pagamento, NotaFiscal

@admin.register(Pagamento)
class PagamentoAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'tipo', 'valor', 'status', 'data_pagamento')
    list_filter = ('status', 'tipo_pagador', 'tipo')
    search_fields = ('usuario__username', 'observacoes')
    date_hierarchy = 'data_pagamento'
    readonly_fields = ('data_pagamento',)

@admin.register(NotaFiscal)
class NotaFiscalAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome_emissor', 'cnpj_emissor', 'data_emissao')
    search_fields = ('nome_emissor', 'cnpj_emissor')
    readonly_fields = ('data_emissao',)