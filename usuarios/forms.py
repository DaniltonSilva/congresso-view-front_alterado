# usuarios/forms.py
from __future__ import annotations

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError

# Importe os modelos necessários
from .models import Perfil, Formacao

User = get_user_model()

def only_digits(value: str | None) -> str:
    """Extrai apenas dígitos de uma string."""
    import re
    return re.sub(r"\D", "", value or "")

class RegistroForm(UserCreationForm):
    first_name = forms.CharField(label="Nome", max_length=150)
    last_name = forms.CharField(label="Sobrenome", max_length=150, required=False)

    documento = forms.CharField(label="CPF/CNPJ", max_length=18)
    data_nascimento = forms.DateField(
        label="Data de nascimento",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    formacao = forms.ChoiceField(
        label="Formação", 
        choices=[("", "Selecione")] + list(Formacao.choices), 
        required=False
    )

    cep = forms.CharField(label="CEP", max_length=9, required=False)
    logradouro = forms.CharField(label="Logradouro", max_length=120, required=False)
    numero = forms.CharField(label="Número", max_length=20, required=False)
    complemento = forms.CharField(label="Complemento", max_length=60, required=False)
    bairro = forms.CharField(label="Bairro", max_length=80, required=False)
    cidade = forms.CharField(label="Cidade", max_length=80, required=False)
    estado = forms.CharField(label="UF", max_length=2, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        # Certifique-se de que 'username' ou 'email' existam no seu modelo de User
        fields = ("email", "first_name", "last_name")

    def clean_documento(self):
        doc = self.cleaned_data.get("documento")
        digits = only_digits(doc)
        if not digits:
            raise ValidationError("Documento inválido.")
        return digits

    def save(self, commit=True):
        user = super().save(commit=False)
        
        # Ajuste de campos básicos do User
        user.email = self.cleaned_data.get("email", "").strip().lower()
        user.first_name = self.cleaned_data.get("first_name", "").strip()
        user.last_name = self.cleaned_data.get("last_name", "").strip()
        
        # Se o seu sistema usa email como username:
        if not user.username:
            user.username = user.email

        if commit:
            user.save()
            # Garante a existência do perfil (OneToOneField)
            perfil, created = Perfil.objects.get_or_create(user=user)

            # Atualiza os dados do perfil com os campos do formulário
            perfil.documento = self.cleaned_data.get("documento")
            perfil.data_nascimento = self.cleaned_data.get("data_nascimento")
            perfil.formacao = self.cleaned_data.get("formacao", "")
            perfil.cep = self.cleaned_data.get("cep", "")
            perfil.logradouro = self.cleaned_data.get("logradouro", "")
            perfil.numero = self.cleaned_data.get("numero", "")
            perfil.complemento = self.cleaned_data.get("complemento", "")
            perfil.bairro = self.cleaned_data.get("bairro", "")
            perfil.cidade = self.cleaned_data.get("cidade", "")
            perfil.estado = (self.cleaned_data.get("estado", "") or "").upper()
            
            perfil.save()

        return user

# =============================================================================
# CORREÇÃO DO IMPORT ERROR:
# Define CadastroGeralForm como um apelido para RegistroForm
# =============================================================================
CadastroGeralForm = RegistroForm