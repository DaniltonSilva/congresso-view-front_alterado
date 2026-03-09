# eventos/views.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template import TemplateDoesNotExist
from django.template.loader import get_template
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import activate, get_language

# Importações sincronizadas com o novo eventos/models.py para evitar ImportError
from .models import (
    CoreCongresso,
    LinhaPesquisa,
    SubmissaoArtigo,
    StatusCongresso,
    StatusSubmissao,
)

# -----------------------------
# Configurações de Idioma
# -----------------------------
SUPPORTED_LANGS = ("pt", "en", "es")

@dataclass(frozen=True)
class MenuItem:
    key: str
    label: str
    url: str
    public: bool = True

def _pick_language(request: HttpRequest, congresso: CoreCongresso) -> str:
    """Define o idioma baseado na sessão, parâmetro GET ou navegador."""
    session_key = f"vc_congresso_lang_{congresso.slug}"
    qlang = (request.GET.get("lang") or "").strip().lower()
    
    if qlang in SUPPORTED_LANGS:
        request.session[session_key] = qlang
        return qlang

    slang = (request.session.get(session_key) or "").strip().lower()
    if slang in SUPPORTED_LANGS:
        return slang

    req_lang = (get_language() or "").split("-")[0].lower()
    if req_lang in SUPPORTED_LANGS:
        return req_lang

    return "pt"

def _activate_language(lang: str) -> None:
    activate(lang)

# -----------------------------
# Views de Utilidade e Menu
# -----------------------------
def _menu_default(congresso: CoreCongresso) -> list[MenuItem]:
    base = f"/{congresso.slug}/"
    return [
        MenuItem("home", "Início", base, True),
        MenuItem("areas", "Áreas", base + "areas/", True),
        MenuItem("programacao", "Programação", base + "programacao/", True),
        MenuItem("informacoes", "Informações", base + "informacoes/", True),
    ]

def _menu_from_congresso(congresso: CoreCongresso) -> list[MenuItem]:
    # Expansível para carregar menu_json se existir no futuro
    return _menu_default(congresso)

def _can_preview_congresso(user: Any, congresso: CoreCongresso) -> bool:
    """Verifica se o usuário tem permissão de visualizar congresso não publicado."""
    if not user.is_authenticated:
        return False
    if user.is_staff or user.is_superuser:
        return True
    # Valida o responsável através do relacionamento no CoreCongresso
    if hasattr(congresso, 'responsavel') and congresso.responsavel == user:
        return True
    return False

def _congresso_publico_or_preview_or_404(request: HttpRequest, congresso_slug: str) -> CoreCongresso:
    """Busca o congresso e valida permissão de acesso (Público ou Preview)."""
    congresso = get_object_or_404(CoreCongresso, slug=congresso_slug, ativo=True)

    if congresso.status == StatusCongresso.PUBLICADO:
        return congresso
    
    if _can_preview_congresso(request.user, congresso):
        return congresso

    raise Http404("Congresso não disponível no momento.")

def _base_context(request: HttpRequest, congresso: CoreCongresso) -> dict[str, Any]:
    """Monta o contexto base para todas as páginas do evento."""
    lang = _pick_language(request, congresso)
    _activate_language(lang)
    hoje = timezone.localdate()
    
    # Previne quebra se campos de data estiverem vazios
    data_inicio = getattr(congresso, 'data_inicio', None)
    data_fim = getattr(congresso, 'data_fim', None)

    return {
        "congresso": congresso,
        "lang": lang,
        "langs": SUPPORTED_LANGS,
        "menu": _menu_from_congresso(congresso),
        "preview_mode": congresso.status != StatusCongresso.PUBLICADO,
        "evento_ja_encerrado": bool(data_fim and data_fim < hoje),
        "evento_ainda_nao_comecou": bool(data_inicio and data_inicio > hoje),
        "login_url": f"{reverse('login')}?next=/{congresso.slug}/painel/",
    }

# -----------------------------
# Views Públicas
# -----------------------------
def congresso_home(request: HttpRequest, congresso_slug: str) -> HttpResponse:
    congresso = _congresso_publico_or_preview_or_404(request, congresso_slug)
    ctx = _base_context(request, congresso)
    
    linhas_qs = LinhaPesquisa.objects.filter(congresso=congresso, ativa=True).order_by("ordem")
    
    ctx.update({
        "linhas": linhas_qs,
        "stats": {
            "linhas": linhas_qs.count(),
            "submissoes": SubmissaoArtigo.objects.filter(congresso=congresso).count(),
        }
    })
    return render(request, "eventos/congresso_home.html", ctx)

def congresso_pagina(request: HttpRequest, congresso_slug: str, page: str) -> HttpResponse:
    congresso = _congresso_publico_or_preview_or_404(request, congresso_slug)
    ctx = _base_context(request, congresso)
    
    page = (page or "").strip().lower()
    template_name = f"eventos/pages/{page}.html"
    
    try:
        get_template(template_name)
    except TemplateDoesNotExist:
        raise Http404("A página solicitada ainda não está disponível.")

    return render(request, template_name, ctx)

@login_required
def painel_congresso(request: HttpRequest, congresso_slug: str) -> HttpResponse:
    congresso = get_object_or_404(CoreCongresso, slug=congresso_slug, ativo=True)
    ctx = _base_context(request, congresso)

    if not _can_preview_congresso(request.user, congresso) and congresso.status != StatusCongresso.PUBLICADO:
        raise Http404()

    qs = SubmissaoArtigo.objects.filter(congresso=congresso)
    ctx["kpis"] = {
        "submissoes": qs.count(),
        "aprovados": qs.filter(status=StatusSubmissao.APROVADO).count(),
    }
    return render(request, "eventos/painel_congresso.html", ctx)

# -----------------------------
# CORREÇÃO DEFINITIVA: set_idioma (Resolve AttributeError)
# -----------------------------
def set_idioma(request: HttpRequest, congresso_slug: str, lang: str) -> HttpResponse:
    """Define o idioma do congresso na sessão e redireciona (Sincronizado com urls.py)."""
    get_object_or_404(CoreCongresso, slug=congresso_slug, ativo=True)

    lang = (lang or "").strip().lower()
    if lang in SUPPORTED_LANGS:
        session_key = f"vc_congresso_lang_{congresso_slug}"
        request.session[session_key] = lang
        messages.success(request, f"Idioma alterado para {lang.upper()}.")
    else:
        messages.error(request, "O idioma selecionado não é suportado.")

    next_url = request.GET.get("next") or request.META.get("HTTP_REFERER") or f"/{congresso_slug}/"
    return redirect(next_url)