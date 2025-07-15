from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .views import ArtigoViewSet

app_name = 'artigos'

# 🔁 Router para API REST
router = DefaultRouter()
router.register(r'api/artigos', ArtigoViewSet, basename='artigos')

urlpatterns = [
    # 🌐 View tradicional (formulário HTML)
    path('submeter/', views.submeter_artigo, name='submeter_artigo'),

    # 🔁 API REST
    path('', include(router.urls)),
]
