from django import forms
from .models import Pagamento, TIPO_PAGADOR, TIPO_PAGAMENTO

class PagamentoForm(forms.ModelForm):
    tipo_pagador = forms.ChoiceField(choices=TIPO_PAGADOR, label='Tipo de Pagador')
    tipo = forms.ChoiceField(choices=TIPO_PAGAMENTO, label='Tipo de Pagamento')
    valor = forms.DecimalField(label='Valor (R$)', min_value=0.01, decimal_places=2)
    comprovante = forms.FileField(
        required=False,
        label='Comprovante (PDF ou imagem)',
        help_text='Envie um comprovante de pagamento se necessário.'
    )
    observacoes = forms.CharField(
        required=False,
        label='Observações',
        widget=forms.Textarea(attrs={'rows': 3}),
    )

    class Meta:
        model = Pagamento
        fields = ['tipo_pagador', 'tipo', 'valor', 'comprovante', 'observacoes']

    def clean_comprovante(self):
        comprovante = self.cleaned_data.get('comprovante')
        if comprovante:
            if comprovante.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Tamanho máximo permitido: 5MB")
            if not comprovante.name.lower().endswith(('.pdf', '.jpg', '.jpeg', '.png')):
                raise forms.ValidationError("Somente arquivos PDF ou imagem são permitidos.")
        return comprovante