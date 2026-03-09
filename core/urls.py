# core/urls.py
from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    # =========================
    # Site raiz (público)
    # =========================
    path("", views.home, name="home"),

    # (Opcional) páginas institucionais
    # path("sobre/", views.sobre, name="sobre"),
    # path("contato/", views.contato, name="contato"),

    # =========================
    # Conta / Perfis (PF/PJ)
    # =========================
    path(
        "conta/pessoa-fisica/cadastrar/",
        views.cadastrar_pessoa_fisica,
        name="cadastrar_pessoa_fisica",
    ),
    path(
        "conta/pessoa-juridica/cadastrar/",
        views.cadastrar_pessoa_juridica,
        name="cadastrar_pessoa_juridica",
    ),

    # =========================
    # Planos / Assinaturas (público: compra/upgrade)
    # =========================
    path("planos/", views.escolher_plano, name="planos"),
    path("planos/<int:plano_id>/", views.detalhes_plano, name="plano_detalhe"),
    path("planos/<int:plano_id>/pagamento/", views.pagamento_plano, name="plano_pagamento"),

    # ---- Aliases de compatibilidade (mantém templates antigos funcionando) ----
    # (se você já usou core:escolher_plano, core:detalhes_plano, etc.)
    path("escolher-plano/", views.escolher_plano, name="escolher_plano"),
    path("plano/<int:plano_id>/", views.detalhes_plano, name="detalhes_plano"),
    path("plano/<int:plano_id>/pagamento/", views.pagamento_plano, name="pagamento_plano"),

    # =========================
    # Backoffice / Admin (ideal: só staff)
    # =========================
    path("admin/planos/cadastrar/", views.cadastrar_plano, name="cadastrar_plano"),
    path("admin/assinaturas/cadastrar/", views.cadastrar_assinatura, name="cadastrar_assinatura"),

    # =========================
    # Financeiro (ideal: só staff)
    # =========================
    path(
        "admin/financeiro/transacoes/cadastrar/",
        views.cadastrar_transacao,
        name="cadastrar_transacao",
    ),
    path(
        "admin/financeiro/notas-fiscais/cadastrar/",
        views.cadastrar_nota_fiscal,
        name="cadastrar_nota_fiscal",
    ),

    # =========================
    # Páginas auxiliares (middleware/decorators)
    # =========================
    path("acesso/plano-expirado/", views.plano_expirado, name="plano_expirado"),
    path("acesso/acesso-negado/", views.acesso_negado, name="acesso_negado"),
    path("acesso/sem-acesso/", views.sem_acesso, name="sem_acesso"),
]