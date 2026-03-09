# portal/views.py
from __future__ import annotations

from django.shortcuts import render, redirect
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_GET


@require_GET
def home(request):
    # template que você já criou: portal/index.html
    return render(request, "portal/index.html")


@require_GET
def dashboard_redirect(request):
    """
    Redireciona para o dashboard real do sistema.
    Primeiro tenta por 'name' (reverse). Se não achar, cai no path fixo.
    """
    try:
        return redirect(reverse("dashboard"))
    except NoReverseMatch:
        return redirect("/dashboard/")


@require_GET
def cadastro_redirect(request):
    """
    Redireciona para a página real de cadastro.
    """
    try:
        return redirect(reverse("cadastro_geral"))
    except NoReverseMatch:
        return redirect("/cadastro/")
