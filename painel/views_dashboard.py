# painel/views_dashboard.py
from __future__ import annotations
from datetime import date
from typing import Optional

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import TemplateView
from django.utils.timezone import now

from core.analytics import assinaturas_kpis, financeiros_kpis
from artigos.analytics import artigos_kpis

class IsAdminMixin(UserPassesTestMixin):
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and (u.is_superuser or u.is_staff)

class AdminDashboardView(LoginRequiredMixin, IsAdminMixin, TemplateView):
    template_name = "dashboard_admin.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # filtros opcionais por período
        start_str = self.request.GET.get("start")
        end_str = self.request.GET.get("end")
        start = date.fromisoformat(start_str) if start_str else None
        end = date.fromisoformat(end_str) if end_str else None

        ctx["ass_kpis"] = assinaturas_kpis(start, end)
        ctx["fin_kpis"] = financeiros_kpis(start, end)
        ctx["now"] = now()
        return ctx

class LiderDashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard_lider.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["art_kpis"] = artigos_kpis(user=self.request.user, start=None, end=None)
        ctx["evento"] = None
        return ctx
