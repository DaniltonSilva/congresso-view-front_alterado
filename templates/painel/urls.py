from django.urls import path
from . import views

app_name = 'painel'

urlpatterns = [
    path('relatorios/', views.relatorios, name='relatorios'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
]
