from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .views import UsuarioViewSet

app_name = 'usuarios'

# 🔁 DRF Router para a API REST
router = DefaultRouter()
router.register(r'api/usuarios', UsuarioViewSet, basename='usuarios')

urlpatterns = [
    # 🌐 View tradicional para o formulário de cadastro
    path('cadastro/', views.cadastro_geral, name='cadastro_geral'),

    # 🔁 API REST endpoints
    path('', include(router.urls)),
]
