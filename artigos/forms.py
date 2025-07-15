
from django import forms
from .models import Artigo

class ArtigoForm(forms.ModelForm):
    class Meta:
        model = Artigo
        fields = ['titulo', 'resumo', 'norma', 'arquivo_pdf']
        widgets = {
            'resumo': forms.Textarea(attrs={'rows': 4}),
        }
