from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# 🔁 DRF Router para o ViewSet de Avaliação
router = DefaultRouter()
router.register(r'', views.AvaliacaoViewSet, basename='avaliacao')

urlpatterns = [
    # 🌐 Rota para a view baseada em função (formulário HTML)
    path('avaliar/<int:artigo_id>/', views.avaliar_artigo, name='avaliar_artigo'),

    # 🔁 Rotas da API REST
    path('api/', include(router.urls)),
]