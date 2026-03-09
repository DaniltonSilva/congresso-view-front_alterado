# painel/urls.py
from django.urls import path

# === Views “sempre presentes” (as que você já tem) ===
from .views_dashboard import AdminDashboardView, LiderDashboardView
from .views import DashboardEventoView

app_name = "painel"

# === Imports opcionais (rotas só entram se as views existirem) ===
try:
    from .views_dashboard import (
        OrganizadorDashboardView,
        AvaliadorDashboardView,
        AutorDashboardView,
        ParticipanteDashboardView,
        RoleSwitchView,  # uma view opcional para decidir dashboard por papel
    )
except Exception:
    OrganizadorDashboardView = None
    AvaliadorDashboardView = None
    AutorDashboardView = None
    ParticipanteDashboardView = None
    RoleSwitchView = None

try:
    # página de relatórios e exportação CSV do evento
    from .views_reports import RelatoriosEventoView, ExportarEventoCSVView
except Exception:
    RelatoriosEventoView = None
    ExportarEventoCSVView = None

try:
    # endpoint JSON de métricas do evento (para cards/graphs do dashboard)
    from .views_api import EventoMetricsJSONView
except Exception:
    EventoMetricsJSONView = None

urlpatterns = [
    # Dashboards principais existentes
    path("dashboard/admin/", AdminDashboardView.as_view(), name="dashboard-admin"),
    path("dashboard/lider/", LiderDashboardView.as_view(), name="dashboard-lider"),

    # Dashboard do evento (por ID)
    path("evento/<int:pk>/", DashboardEventoView.as_view(), name="dashboard_evento"),
]

# ---- Aliases/rotas por papel (apenas se existirem) ----
if RoleSwitchView:
    urlpatterns += [
        path("dashboard/", RoleSwitchView.as_view(), name="dashboard"),
    ]

if OrganizadorDashboardView:
    urlpatterns += [
        path("dashboard/organizador/", OrganizadorDashboardView.as_view(), name="dashboard-organizador"),
    ]

if AvaliadorDashboardView:
    urlpatterns += [
        path("dashboard/avaliador/", AvaliadorDashboardView.as_view(), name="dashboard-avaliador"),
    ]

if AutorDashboardView:
    urlpatterns += [
        path("dashboard/autor/", AutorDashboardView.as_view(), name="dashboard-autor"),
    ]

if ParticipanteDashboardView:
    urlpatterns += [
        path("dashboard/participante/", ParticipanteDashboardView.as_view(), name="dashboard-participante"),
    ]

# ---- Extras escopados ao evento (opcionais) ----
if RelatoriosEventoView:
    urlpatterns += [
        path(
            "evento/<int:pk>/relatorios/",
            RelatoriosEventoView.as_view(),
            name="evento-relatorios",
        ),
    ]

if ExportarEventoCSVView:
    urlpatterns += [
        path(
            "evento/<int:pk>/exportar/<str:tipo>.csv",
            ExportarEventoCSVView.as_view(),
            name="evento-exportar-csv",
        ),
    ]

if EventoMetricsJSONView:
    urlpatterns += [
        path(
            "evento/<int:pk>/metricas/",
            EventoMetricsJSONView.as_view(),
            name="evento-metricas-json",
        ),
    ]

# ---- Alternativa por slug (se você decidir ter slug no modelo) ----
# não conflita com a de <int:pk> e tem nome próprio para reverse()
try:
    urlpatterns += [
        path(
            "evento/slug/<slug:slug>/",
            DashboardEventoView.as_view(),
            name="dashboard_evento_slug",
        ),
    ]
except Exception:
    # se a view não aceitar slug ou o modelo não tiver slug, ignoramos
    pass
