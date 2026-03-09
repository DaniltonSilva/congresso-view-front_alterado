# painel/views.py
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView
from django.core.exceptions import PermissionDenied

# Alterado de Congresso para CoreCongresso para corrigir o ImportError
from eventos.models import CoreCongresso
from .metrics import metrics_congresso

class DashboardEventoView(LoginRequiredMixin, TemplateView):
    template_name = "painel/dashboard_evento.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        
        # Busca o congresso usando o nome correto do modelo
        congresso = get_object_or_404(CoreCongresso, pk=self.kwargs["pk"])
        
        # Opcional: Verificação básica de segurança
        # Garante que o usuário tem relação com o evento (se houver um campo 'organizador' ou similar)
        # if hasattr(congresso, 'organizador') and congresso.organizador != self.request.user:
        #     raise PermissionDenied("Você não tem permissão para acessar este painel.")

        ctx["congresso"] = congresso
        ctx["metrics"] = metrics_congresso(congresso)
        return ctx