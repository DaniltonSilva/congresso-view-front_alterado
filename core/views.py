from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from datetime import timedelta, date
from .forms import (
    PessoaFisicaForm,
    PessoaJuridicaForm,
    PlanoUsoForm,
    AssinaturaForm,
    TransacaoForm,
    NotaFiscalForm,
    PagamentoPlanoForm
)
from .models import PlanoUso, Assinatura, PessoaJuridica, Transacao


def cadastrar_pessoa_fisica(request):
    if request.method == 'POST':
        form = PessoaFisicaForm(request.POST)
        if form.is_valid():
            pessoa = form.save(commit=False)
            pessoa.user = request.user
            pessoa.save()
            return redirect('core:cadastrar_pessoa_fisica')
    else:
        form = PessoaFisicaForm()
    return render(request, 'core/cadastrar_pessoa_fisica.html', {'form': form})


def cadastrar_pessoa_juridica(request):
    if request.method == 'POST':
        form = PessoaJuridicaForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('core:cadastrar_pessoa_juridica')
    else:
        form = PessoaJuridicaForm()
    return render(request, 'core/cadastrar_pessoa_juridica.html', {'form': form})


def cadastrar_plano(request):
    if request.method == 'POST':
        form = PlanoUsoForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('core:cadastrar_plano')
    else:
        form = PlanoUsoForm()
    return render(request, 'core/cadastrar_plano.html', {'form': form})


def cadastrar_assinatura(request):
    if request.method == 'POST':
        form = AssinaturaForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('core:cadastrar_assinatura')
    else:
        form = AssinaturaForm()
    return render(request, 'core/cadastrar_assinatura.html', {'form': form})


def cadastrar_transacao(request):
    if request.method == 'POST':
        form = TransacaoForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('core:cadastrar_transacao')
    else:
        form = TransacaoForm()
    return render(request, 'core/cadastrar_transacao.html', {'form': form})


def cadastrar_nota_fiscal(request):
    if request.method == 'POST':
        form = NotaFiscalForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('core:cadastrar_nota_fiscal')
    else:
        form = NotaFiscalForm()
    return render(request, 'core/cadastrar_nota_fiscal.html', {'form': form})


@login_required
def escolher_plano(request):
    planos = PlanoUso.objects.all()
    return render(request, 'core/escolher_plano.html', {'planos': planos})


@login_required
def detalhes_plano(request, plano_id):
    plano = get_object_or_404(PlanoUso, id=plano_id)
    return render(request, 'core/detalhes_plano.html', {'plano': plano})


@login_required
def pagamento_plano(request, plano_id):
    plano = get_object_or_404(PlanoUso, id=plano_id)

    if request.method == 'POST':
        form = PagamentoPlanoForm(request.POST)
        if form.is_valid():
            transacao = form.save(commit=False)
            transacao.usuario = request.user
            transacao.valor = plano.preco
            transacao.status = 'confirmado'
            transacao.save()

            # Vincula assinatura se for PJ
            entidade = PessoaJuridica.objects.filter(responsavel=request.user).first()
            if entidade:
                Assinatura.objects.create(
                    pessoa_juridica=entidade,
                    plano=plano,
                    data_inicio=date.today(),
                    data_fim=date.today() + timedelta(days=plano.duracao_dias),
                    ativo=True
                )

            return redirect('dashboard')
    else:
        form = PagamentoPlanoForm()

    return render(request, 'core/pagamento.html', {'plano': plano, 'form': form})
