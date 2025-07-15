from django.shortcuts import render, redirect
from django.contrib.auth import login
from .forms import CadastroGeralForm
from core.models import PessoaFisica, PessoaJuridica

# 🔁 DRF
from rest_framework import viewsets
from .models import Usuario
from .serializers import UsuarioSerializer


# 🌐 View tradicional (cadastro unificado para PF e PJ)
def cadastro_geral(request):
    if request.method == 'POST':
        form = CadastroGeralForm(request.POST)
        if form.is_valid():
            usuario = form.save(commit=False)
            usuario.email = form.cleaned_data['email']
            usuario.first_name = form.cleaned_data.get('nome', '')
            usuario.save()

            tipo = form.cleaned_data['tipo']
            if tipo == 'pf':
                PessoaFisica.objects.create(
                    user=usuario,
                    cpf=form.cleaned_data['cpf'],
                    telefone=form.cleaned_data['telefone'],
                    endereco=form.cleaned_data['endereco']
                )
            elif tipo == 'pj':
                PessoaJuridica.objects.create(
                    responsavel=usuario,
                    nome_fantasia=form.cleaned_data['nome_fantasia'],
                    razao_social=form.cleaned_data['razao_social'],
                    cnpj=form.cleaned_data['cnpj'],
                    telefone=form.cleaned_data['telefone_pj'],
                    email=form.cleaned_data['email_pj'],
                    endereco=form.cleaned_data['endereco_pj']
                )

            login(request, usuario)
            return redirect('escolher_plano')  # ajuste a rota conforme sua URL configurada
    else:
        form = CadastroGeralForm()

    return render(request, 'usuarios/cadastro_geral.html', {'form': form})


# 🔁 API REST ViewSet
class UsuarioViewSet(viewsets.ModelViewSet):
    queryset = Usuario.objects.all()
    serializer_class = UsuarioSerializer