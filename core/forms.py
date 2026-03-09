# core/forms.py
from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils.timezone import now

from .models import (
    PessoaFisica,
    PessoaJuridica,
    PlanoUso,
    Assinatura,
    Transacao,
    NotaFiscal,
)

# --- Validadores simples (sem libs externas) ---
cpf_validator = RegexValidator(
    regex=r'^\d{11}$',
    message="CPF deve conter 11 dígitos (apenas números).",
)

cnpj_validator = RegexValidator(
    regex=r'^\d{14}$',
    message="CNPJ deve conter 14 dígitos (apenas números).",
)


# ========================
#  PESSOA FÍSICA / JURÍDICA
# ========================

class PessoaFisicaForm(forms.ModelForm):
    # inclui nome_completo que está no model
    nome_completo = forms.CharField(max_length=255, label="Nome completo")

    class Meta:
        model = PessoaFisica
        fields = ["nome_completo", "cpf", "telefone", "endereco"]
        widgets = {
            "nome_completo": forms.TextInput(attrs={"placeholder": "Nome completo"}),
            "cpf": forms.TextInput(attrs={"placeholder": "Somente números"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(DDD) 99999-9999"}),
            "endereco": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_cpf(self):
        cpf = (self.cleaned_data.get("cpf") or "").replace(".", "").replace("-", "").strip()
        cpf_validator(cpf)
        return cpf  # salvo sem máscara


class PessoaJuridicaForm(forms.ModelForm):
    class Meta:
        model = PessoaJuridica
        # NÃO expor 'responsavel' no formulário público (setado na view)
        fields = ["nome_fantasia", "razao_social", "cnpj", "telefone", "email", "endereco"]
        widgets = {
            "nome_fantasia": forms.TextInput(attrs={"placeholder": "Nome fantasia"}),
            "razao_social": forms.TextInput(attrs={"placeholder": "Razão social"}),
            "cnpj": forms.TextInput(attrs={"placeholder": "Somente números"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(DDD) 99999-9999"}),
            "endereco": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_cnpj(self):
        cnpj = (self.cleaned_data.get("cnpj") or "").replace(".", "").replace("-", "").replace("/", "").strip()
        cnpj_validator(cnpj)
        return cnpj  # salvo sem máscara


# ==============
#  PLANOS / STAFF
# ==============

class PlanoUsoForm(forms.ModelForm):
    class Meta:
        model = PlanoUso
        fields = ["nome", "descricao", "preco", "duracao_dias", "inclui_pagamentos", "inclui_avaliacoes"]
        widgets = {
            "descricao": forms.Textarea(attrs={"rows": 3}),
        }


class AssinaturaForm(forms.ModelForm):
    """
    Form administrativo (staff). Para fluxo do usuário final, usar pagamento_plano.
    """
    class Meta:
        model = Assinatura
        fields = ["pessoa_juridica", "plano", "data_fim", "ativo"]

    def clean(self):
        cleaned = super().clean()
        data_fim = cleaned.get("data_fim")
        if data_fim and data_fim < now().date():
            raise ValidationError("A data de término não pode ser no passado.")
        return cleaned


# ====================
#  FINANCEIRO / STAFF
# ====================

class TransacaoForm(forms.ModelForm):
    """
    Administrativo: expõe usuario/valor/status. No fluxo público, usar PagamentoPlanoForm.
    """
    class Meta:
        model = Transacao
        fields = ["usuario", "valor", "tipo_pagamento", "status"]


class NotaFiscalForm(forms.ModelForm):
    class Meta:
        model = NotaFiscal
        fields = ["transacao", "nome_emissor", "cnpj_emissor", "xml", "pdf"]

    def clean_cnpj_emissor(self):
        cnpj = (self.cleaned_data.get("cnpj_emissor") or "").replace(".", "").replace("-", "").replace("/", "").strip()
        cnpj_validator(cnpj)
        return cnpj


# =========================
#  FLUXO PÚBLICO: PAGAMENTO
# =========================

class PagamentoPlanoForm(forms.ModelForm):
    """
    Formulário ‘leve’ para o usuário final selecionar meio de pagamento (placeholder).
    A Transacao completa é construída na view, garantindo segurança (usuario, valor).
    """
    CUPOM_HELP = "Se tiver um cupom de desconto, informe aqui (opcional)."

    cupom = forms.CharField(required=False, max_length=50, help_text=CUPOM_HELP)

    class Meta:
        model = Transacao
        fields = ["tipo_pagamento"]  # 'status' e 'valor' são definidos na view
        widgets = {
            "tipo_pagamento": forms.Select(attrs={"class": "form-select"}),
        }

    def clean_cupom(self):
        # Aqui você pode validar cupom (ex.: prefixo, expiração, etc.)
        return (self.cleaned_data.get("cupom") or "").strip()