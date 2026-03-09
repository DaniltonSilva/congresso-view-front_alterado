from __future__ import annotations

from django.urls import path
from . import views

# REMOVIDO: app_name = "portal" 
# Retiramos o app_name para que 'home' e 'index' fiquem visíveis globalmente.

urlpatterns = [
    path("", views.home, name="home"),
    path("", views.home, name="index"),  # alias (compatibilidade)

    path("dashboard/", views.dashboard_redirect, name="dashboard"),

    path("cadastro/", views.cadastro_redirect, name="cadastro"),
    path("cadastro/", views.cadastro_redirect, name="cadastro_geral"),  # alias
]