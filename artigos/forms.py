from django import forms
from django.core.validators import FileExtensionValidator
from .models import Artigo


class ArtigoForm(forms.ModelForm):
    class Meta:
        model = Artigo
        fields = ['titulo', 'resumo', 'norma', 'arquivo_pdf']
        widgets = {
            'resumo': forms.Textarea(attrs={
                'rows': 6,
                'placeholder': 'Escreva o resumo do seu artigo (mínimo 100 caracteres)...'
            }),
            'titulo': forms.TextInput(attrs={
                'placeholder': 'Título completo do artigo'
            }),
        }

    def clean_titulo(self):
        titulo = self.cleaned_data.get('titulo', '').strip()
        if len(titulo) < 10:
            raise forms.ValidationError("O título deve ter pelo menos 10 caracteres.")
        if len(titulo) > 255:
            raise forms.ValidationError("O título deve ter no máximo 255 caracteres.")
        return titulo

    def clean_resumo(self):
        resumo = self.cleaned_data.get('resumo', '').strip()
        if len(resumo) < 100:
            raise forms.ValidationError("O resumo deve ter pelo menos 100 caracteres.")
        if len(resumo) > 5000:
            raise forms.ValidationError("O resumo deve ter no máximo 5000 caracteres.")
        return resumo

    def clean_arquivo_pdf(self):
        pdf = self.cleaned_data.get('arquivo_pdf')
        if pdf:
            if pdf.size > 10 * 1024 * 1024:
                raise forms.ValidationError("Arquivo muito grande. Tamanho máximo: 10MB.")
            if not pdf.name.lower().endswith('.pdf'):
                raise forms.ValidationError("Apenas arquivos PDF são aceitos.")
        return pdf
