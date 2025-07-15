from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from viewcongresso import views  # index, dashboard, login_view, logout_view
from usuarios.views import cadastro_geral  # novo view de cadastro unificado
from django.contrib.auth import views as auth_views

# 🔁 DRF ViewSets (API REST)
from rest_framework.routers import DefaultRouter
from usuarios.views import UsuarioViewSet
from artigos.views import ArtigoViewSet
from avaliacao.views import AvaliacaoViewSet

# Configurar o roteador do DRF
router = DefaultRouter()
router.register(r'usuarios', UsuarioViewSet)
router.register(r'artigos', ArtigoViewSet)
router.register(r'avaliacoes', AvaliacaoViewSet)

urlpatterns = [
    # 🔧 Admin do Django
    path('admin/', admin.site.urls),

    # 🌐 Páginas principais
    path('', views.index, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('cadastro/', cadastro_geral, name='cadastro_geral'),

    # 🔧 Apps da plataforma
    path('usuarios/', include('usuarios.urls')),
    path('artigos/', include('artigos.urls')),
    path('avaliacao/', include('avaliacao.urls')),
    path('certificados/', include('certificados.urls')),
    path('pagamentos/', include('pagamentos.urls')),
    path('painel/', include('painel.urls')),
    path('core/', include('core.urls')),

    # 🔐 Autenticação social
    path('auth/', include('social_django.urls', namespace='social')),

    # 🔐 Recuperação de senha
    path('password_reset/', auth_views.PasswordResetView.as_view(), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),

    # 🔁 API REST
    path('api/', include(router.urls)),
]

# 📁 Servir arquivos de mídia em modo DEBUG
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)