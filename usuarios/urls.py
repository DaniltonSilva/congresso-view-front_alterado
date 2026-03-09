# usuarios/urls.py
from __future__ import annotations

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

app_name = "usuarios"

router = DefaultRouter()
router.register(r"usuarios", views.UsuarioViewSet, basename="usuarios")

urlpatterns = [
    # Web
    path("cadastro/", views.cadastro_geral, name="cadastro_geral"),

    # API
    path("api/", include((router.urls, "usuarios"), namespace="api")),
]