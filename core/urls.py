from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('pessoa-fisica/cadastrar/', views.cadastrar_pessoa_fisica, name='cadastrar_pessoa_fisica'),
    path('pessoa-juridica/cadastrar/', views.cadastrar_pessoa_juridica, name='cadastrar_pessoa_juridica'),
    path('plano/cadastrar/', views.cadastrar_plano, name='cadastrar_plano'),
    path('assinatura/cadastrar/', views.cadastrar_assinatura, name='cadastrar_assinatura'),
    path('transacao/cadastrar/', views.cadastrar_transacao, name='cadastrar_transacao'),
    path('nota-fiscal/cadastrar/', views.cadastrar_nota_fiscal, name='cadastrar_nota_fiscal'),

    # Fluxo de escolha e pagamento de plano
    path('escolher-plano/', views.escolher_plano, name='escolher_plano'),
    path('plano/<int:plano_id>/', views.detalhes_plano, name='detalhes_plano'),
    path('plano/<int:plano_id>/pagamento/', views.pagamento_plano, name='pagamento_plano'),
]