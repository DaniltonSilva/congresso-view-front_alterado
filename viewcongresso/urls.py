from __future__ import annotations

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.db import connections
from django.http import JsonResponse
from django.urls import include, path

from . import views as main_views

admin.site.site_header = "ViewCongresso — Administração"
admin.site.site_title = "ViewCongresso Admin"
admin.site.index_title = "Painel Administrativo"


def healthz(request):
    payload = {"status": "ok"}

    if request.GET.get("db") == "1":
        try:
            with connections["default"].cursor() as cur:
                cur.execute("SELECT 1;")
            payload["db"] = "ok"
        except Exception as exc:
            payload["db"] = "error"
            payload["db_error"] = str(exc)
            if request.GET.get("strict") == "1":
                return JsonResponse(payload, status=503)

    return JsonResponse(payload)


urlpatterns = [
    path("healthz/", healthz, name="healthz"),

    path("admin/", admin.site.urls),

    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),

    path("password_reset/", auth_views.PasswordResetView.as_view(), name="password_reset"),
    path("password_reset/done/", auth_views.PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(), name="password_reset_complete"),

    path("auth/", include("social_django.urls", namespace="social")),

    # -------------------------
    # API endpoints (SPA)
    # -------------------------
    path("api/auth/csrf/", main_views.csrf_token_view, name="api_csrf"),
    path("api/auth/login/", main_views.login_view, name="api_login"),
    path("api/auth/logout/", main_views.logout_view, name="api_logout"),
    path("api/auth/me/", main_views.current_user_view, name="api_me"),
    path("api/auth/register/", main_views.register_view, name="api_register"),

    path("api/articles/", main_views.articles_view, name="api_articles"),
    path("api/articles/<int:artigo_id>/", main_views.article_detail_view, name="api_article_detail"),
    path("api/events/", main_views.events_view, name="api_events"),
    path("api/evaluators/", main_views.evaluators_view, name="api_evaluators"),
    path("api/profile/", main_views.user_profile_view, name="api_profile"),
    path("api/reviews/", main_views.my_reviews_view, name="api_reviews"),
    path("api/dashboard/stats/", main_views.dashboard_stats_view, name="api_dashboard_stats"),
    path("api/healthcheck/", main_views.healthcheck, name="api_healthcheck"),

    # -------------------------
    # Apps com prefixo
    # -------------------------
    path("usuarios/", include(("usuarios.urls", "usuarios"), namespace="usuarios")),
    path("certificados/", include(("certificados.urls", "certificados"), namespace="certificados")),
    path("pagamentos/", include(("pagamentos.urls", "pagamentos"), namespace="pagamentos")),
    path("painel/", include(("painel.urls", "painel"), namespace="painel")),
    path("artigos/", include(("artigos.urls", "artigos"), namespace="artigos")),
    path("avaliacao/", include(("avaliacao.urls", "avaliacao"), namespace="avaliacao")),

    path("", include(("core.urls", "core"), namespace="core")),
    path("portal/", include(("core.urls", "core"), namespace="portal")),

    path("<slug:congresso_slug>/", include(("eventos.urls", "eventos"), namespace="eventos")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
