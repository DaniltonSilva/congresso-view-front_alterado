# eventos/urls.py
from __future__ import annotations

from django.urls import path
from . import views

app_name = "eventos"

urlpatterns = [
    # -------------------------------------------------------------------------
    # Landing/Home do congresso: /<congresso_slug>/
    # -------------------------------------------------------------------------
    path("", views.congresso_home, name="home"),

    # -------------------------------------------------------------------------
    # Painel do congresso (área interna): /<congresso_slug>/painel/
    # Deve vir antes das rotas genéricas para não ser confundido com um slug de página
    # -------------------------------------------------------------------------
    path("painel/", views.painel_congresso, name="painel"),

    # -------------------------------------------------------------------------
    # Troca de idioma (Semead-like): /<congresso_slug>/lang/pt/
    # -------------------------------------------------------------------------
    path("lang/<str:lang>/", views.set_idioma, name="set_idioma"),

    # -------------------------------------------------------------------------
    # Atalhos estilo Even3 (URLs “bonitas”)
    # Mapeiam rotas diretas para a view de páginas genéricas
    # -------------------------------------------------------------------------
    path("programacao/", views.congresso_pagina, {"page": "programacao"}, name="programacao"),
    path("submissoes/", views.congresso_pagina, {"page": "submissoes"}, name="submissoes"),
    path("areas/", views.congresso_pagina, {"page": "areas"}, name="areas"),
    path("informacoes/", views.congresso_pagina, {"page": "informacoes"}, name="informacoes"),
    path("anais/", views.congresso_pagina, {"page": "anais"}, name="anais"),
    path("trabalhos/", views.congresso_pagina, {"page": "trabalhos"}, name="trabalhos"),
    path("contato/", views.congresso_pagina, {"page": "contato"}, name="contato"),

    # -------------------------------------------------------------------------
    # Páginas públicas genéricas: /<congresso_slug>/p/<page>/
    # Captura qualquer outra página definida no allowed_pages da view
    # -------------------------------------------------------------------------
    path("p/<str:page>/", views.congresso_pagina, name="pagina"),
]