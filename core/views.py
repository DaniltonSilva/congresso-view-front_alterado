from __future__ import annotations

from datetime import timedelta, date

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse, NoReverseMatch

from .forms import (
    PessoaFisicaForm,
    PessoaJuridicaForm,
    PlanoUsoForm,
    AssinaturaForm,
    TransacaoForm,
    NotaFiscalForm,
    PagamentoPlanoForm,
)
from .models import PlanoUso, Assinatura, PessoaJuridica, Transacao


# ---------------------------
# Helpers (robustos)
# ---------------------------

def is_staff(user) -> bool:
    return bool(user and user.is_active and user.is_staff)

def safe_redirect(viewname: str, fallback: str = "core:home", **kwargs):
    """
    Evita NoReverseMatch em produção. Se a rota não existir, cai para core:home.
    """
    try:
        return redirect(viewname, **kwargs)
    except NoReverseMatch:
        return redirect(fallback)

def get_pj_do_responsavel(user):
    """
    Retorna a PessoaJuridica cujo 'responsavel' é o usuário.
    Hoje pega a primeira (ok para MVP).
    Futuro: escolher PJ ativa via sessão ou tabela de vínculo user<->PJ.
    """
    if not user or not user.is_authenticated:
        return None
    return PessoaJuridica.objects.filter(responsavel=user).order_by("-id").first()

def encerrar_assinaturas_ativas(pj):
    """Desativa assinaturas ativas (evita múltiplas sobreposições)."""
    if pj:
        Assinatura.objects.filter(pessoa_juridica=pj, ativo=True).update(ativo=False)


# ---------------------------
# HOME (plataforma)
# ---------------------------

def home(request):
    """
    Home raiz da plataforma (vitrine):
    - lista congressos publicados/ativos se o app 'eventos' existir
    - não quebra se eventos não estiver pronto
    """
    congressos = []
    try:
        # Import local para não quebrar se o app eventos ainda não estiver finalizado
        from eventos.models import Congresso
        congressos = (
            Congresso.objects
            .filter(ativo=True, status="published")
            .order_by("-data_inicio")
        )
    except Exception:
        # ImportError, AppRegistryNotReady, ou model ainda não migrado:
        congressos = []

    ctx = {"congressos": congressos}
    return render(request, "core/home.html", ctx)


# ---------------------------
# Cadastros básicos
# ---------------------------

@login_required
def cadastrar_pessoa_fisica(request):
    # Se já existir PF vinculada, você pode optar por editar em vez de cadastrar outra.
    # (mantive como cadastro simples)
    if request.method == "POST":
        form = PessoaFisicaForm(request.POST)
        if form.is_valid():
            pessoa = form.save(commit=False)
            pessoa.user = request.user  # garante vínculo
            pessoa.save()
            messages.success(request, "Pessoa Física cadastrada com sucesso.")
            return safe_redirect("core:cadastrar_pessoa_fisica")
        messages.error(request, "Corrija os erros no formulário.")
    else:
        form = PessoaFisicaForm()

    return render(request, "core/cadastrar_pessoa_fisica.html", {"form": form})


@login_required
def cadastrar_pessoa_juridica(request):
    if request.method == "POST":
        form = PessoaJuridicaForm(request.POST)
        if form.is_valid():
            pj = form.save(commit=False)
            pj.responsavel = request.user  # não confia no POST
            pj.save()
            messages.success(request, "Pessoa Jurídica cadastrada com sucesso.")
            return safe_redirect("core:cadastrar_pessoa_juridica")
        messages.error(request, "Corrija os erros no formulário.")
    else:
        form = PessoaJuridicaForm()

    return render(request, "core/cadastrar_pessoa_juridica.html", {"form": form})


# ---------------------------
# Planos e assinaturas (admin do sistema)
# IMPORTANT: ordem dos decorators corrigida
# ---------------------------

@login_required
@user_passes_test(is_staff)
def cadastrar_plano(request):
    if request.method == "POST":
        form = PlanoUsoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Plano cadastrado com sucesso.")
            return safe_redirect("core:cadastrar_plano")
        messages.error(request, "Corrija os erros no formulário.")
    else:
        form = PlanoUsoForm()

    return render(request, "core/cadastrar_plano.html", {"form": form})


@login_required
@user_passes_test(is_staff)
def cadastrar_assinatura(request):
    if request.method == "POST":
        form = AssinaturaForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Assinatura cadastrada com sucesso.")
            return safe_redirect("core:cadastrar_assinatura")
        messages.error(request, "Corrija os erros no formulário.")
    else:
        form = AssinaturaForm()

    return render(request, "core/cadastrar_assinatura.html", {"form": form})


# ---------------------------
# Financeiro (admin do sistema)
# ---------------------------

@login_required
@user_passes_test(is_staff)
def cadastrar_transacao(request):
    if request.method == "POST":
        form = TransacaoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Transação registrada com sucesso.")
            return safe_redirect("core:cadastrar_transacao")
        messages.error(request, "Corrija os erros no formulário.")
    else:
        form = TransacaoForm()

    return render(request, "core/cadastrar_transacao.html", {"form": form})


@login_required
@user_passes_test(is_staff)
def cadastrar_nota_fiscal(request):
    if request.method == "POST":
        form = NotaFiscalForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Nota fiscal cadastrada com sucesso.")
            return safe_redirect("core:cadastrar_nota_fiscal")
        messages.error(request, "Corrija os erros no formulário.")
    else:
        form = NotaFiscalForm()

    return render(request, "core/cadastrar_nota_fiscal.html", {"form": form})


# ---------------------------
# Fluxo de escolha e pagamento de plano (usuário final)
# ---------------------------

@login_required
def escolher_plano(request):
    planos = PlanoUso.objects.all().order_by("preco")
    pj = get_pj_do_responsavel(request.user)
    return render(request, "core/escolher_plano.html", {"planos": planos, "pj": pj})


@login_required
def detalhes_plano(request, plano_id: int):
    plano = get_object_or_404(PlanoUso, id=plano_id)
    pj = get_pj_do_responsavel(request.user)
    return render(request, "core/detalhes_plano.html", {"plano": plano, "pj": pj})


@login_required
@transaction.atomic
def pagamento_plano(request, plano_id: int):
    """
    Fluxo simplificado:
    - Registra Transacao (placeholder)
    - Encerra assinaturas ativas e cria nova assinatura
    """
    plano = get_object_or_404(PlanoUso, id=plano_id)

    pj = get_pj_do_responsavel(request.user)
    if not pj:
        messages.warning(request, "Você precisa cadastrar a sua Pessoa Jurídica antes de assinar um plano.")
        return safe_redirect("core:cadastrar_pessoa_juridica")

    if request.method == "POST":
        form = PagamentoPlanoForm(request.POST)
        if form.is_valid():
            transacao = form.save(commit=False)
            transacao.usuario = request.user
            transacao.valor = plano.preco
            transacao.status = "confirmado"  # TODO: integrar gateway
            transacao.save()

            encerrar_assinaturas_ativas(pj)

            data_inicio = date.today()
            data_fim = (data_inicio + timedelta(days=plano.duracao_dias)) if plano.duracao_dias else None

            Assinatura.objects.create(
                pessoa_juridica=pj,
                plano=plano,
                data_inicio=data_inicio,
                data_fim=data_fim,
                ativo=True,
            )

            messages.success(request, "Pagamento confirmado e assinatura ativada com sucesso.")

            # redireciona para o painel, se existir; senão volta para home
            return safe_redirect("painel:home", fallback="core:home")

        messages.error(request, "Corrija os erros no formulário.")
    else:
        form = PagamentoPlanoForm()

    return render(request, "core/pagamento.html", {"plano": plano, "form": form})


# ---------------------------
# Páginas auxiliares (middleware/decorators)
# ---------------------------

def plano_expirado(request):
    return render(request, "core/plano_expirado.html")

def acesso_negado(request):
    return render(request, "core/acesso_negado.html")

def sem_acesso(request):
    return render(request, "core/sem_acesso.html")