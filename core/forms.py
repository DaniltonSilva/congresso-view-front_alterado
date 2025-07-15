
from django import forms
from .models import (
    PessoaFisica,
    PessoaJuridica,
    PlanoUso,
    Assinatura,
    Transacao,
    NotaFiscal
)

class PessoaFisicaForm(forms.ModelForm):
    class Meta:
        model = PessoaFisica
        fields = ['cpf', 'telefone', 'endereco']

class PessoaJuridicaForm(forms.ModelForm):
    class Meta:
        model = PessoaJuridica
        fields = ['nome_fantasia', 'razao_social', 'cnpj', 'telefone', 'email', 'endereco', 'responsavel']

class PlanoUsoForm(forms.ModelForm):
    class Meta:
        model = PlanoUso
        fields = ['nome', 'descricao', 'preco', 'duracao_dias', 'inclui_pagamentos', 'inclui_avaliacoes']

class AssinaturaForm(forms.ModelForm):
    class Meta:
        model = Assinatura
        fields = ['pessoa_juridica', 'plano', 'data_fim', 'ativo']

class TransacaoForm(forms.ModelForm):
    class Meta:
        model = Transacao
        fields = ['usuario', 'valor', 'tipo_pagamento', 'status']

class NotaFiscalForm(forms.ModelForm):
    class Meta:
        model = NotaFiscal
        fields = ['transacao', 'nome_emissor', 'cnpj_emissor', 'xml', 'pdf']
