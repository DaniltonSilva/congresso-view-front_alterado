from django import forms
from django.contrib.auth.forms import UserCreationForm
from usuarios.models import Usuario
from core.models import PessoaFisica, PessoaJuridica

class CadastroGeralForm(UserCreationForm):
    TIPO_CHOICES = [
        ('pf', 'Pessoa Física (Aluno, Avaliador, Autor)'),
        ('pj', 'Pessoa Jurídica (Organizador)'),
    ]

    tipo = forms.ChoiceField(choices=TIPO_CHOICES, label="Tipo de Cadastro")
    nome = forms.CharField(max_length=255, label="Nome Completo")
    email = forms.EmailField()

    # Pessoa Física
    cpf = forms.CharField(required=False)
    telefone = forms.CharField(required=False)
    endereco = forms.CharField(widget=forms.Textarea, required=False)

    # Pessoa Jurídica
    nome_fantasia = forms.CharField(required=False)
    razao_social = forms.CharField(required=False)
    cnpj = forms.CharField(required=False)
    telefone_pj = forms.CharField(required=False)
    email_pj = forms.EmailField(required=False)
    endereco_pj = forms.CharField(widget=forms.Textarea, required=False)

    class Meta:
        model = Usuario
        fields = ("username", "email", "nome", "tipo", "password1", "password2")

    def clean(self):
        cleaned_data = super().clean()
        tipo = cleaned_data.get("tipo")
        if tipo == 'pf' and not cleaned_data.get("cpf"):
            self.add_error("cpf", "Campo obrigatório para Pessoa Física.")
        if tipo == 'pj' and not cleaned_data.get("cnpj"):
            self.add_error("cnpj", "Campo obrigatório para Pessoa Jurídica.")
        return cleaned_data
