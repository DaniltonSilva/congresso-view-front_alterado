from __future__ import annotations

import json
import logging
from typing import Any, Dict

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, JsonResponse
from django.shortcuts import redirect, render
from django.utils.timezone import now
from django.views.decorators.http import require_http_methods, require_GET

from artigos.models import Artigo
from avaliacao.models import Avaliacao

UserModel = get_user_model()
logger = logging.getLogger(__name__)


# -------------------------
# Utilitarios
# -------------------------

def parse_json(request: HttpRequest) -> Dict[str, Any]:
    if not request.body:
        return {}
    try:
        raw = request.body.decode("utf-8", errors="ignore").strip()
        if not raw:
            return {}
        return json.loads(raw)
    except Exception:
        return {}


def user_payload(user) -> Dict[str, Any]:
    return {
        "id": str(getattr(user, "id", "")),
        "name": (user.get_full_name() or getattr(user, "username", "") or getattr(user, "email", "")),
        "email": getattr(user, "email", ""),
        "role": getattr(user, "tipo_usuario", "autor"),
        "isActive": bool(getattr(user, "is_active", True)),
    }


def _auth_by_email_or_username(request: HttpRequest, email: str, password: str):
    user = authenticate(request, username=email, password=password)
    if user is not None:
        return user

    try:
        u = UserModel.objects.filter(email__iexact=email).only("username").first()
        if not u:
            return None
        return authenticate(request, username=u.username, password=password)
    except Exception:
        return None


def _ensure_csrf_cookie(response, request):
    from django.middleware.csrf import get_token
    get_token(request)
    return response


# -------------------------
# Views tradicionais (server-side)
# -------------------------

@require_GET
def index(request: HttpRequest):
    return render(request, "portal/index.html")


def cadastro_geral(request: HttpRequest):
    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        password = request.POST.get("password") or ""
        name = (request.POST.get("name") or "").strip()

        if not email or not password:
            messages.error(request, "Email e senha são obrigatórios.")
            return render(request, "registration/cadastro_geral.html")

        if UserModel.objects.filter(email__iexact=email).exists():
            messages.error(request, "Usuário já existe.")
            return render(request, "registration/cadastro_geral.html")

        user = UserModel.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=name,
        )
        login(request, user)
        messages.success(request, "Cadastro realizado com sucesso!")
        return redirect("/painel/")

    return render(request, "registration/cadastro_geral.html")


@login_required
def dashboard(request: HttpRequest):
    artigos = Artigo.objects.filter(autor=request.user).order_by("-data_submissao")[:10]
    return render(request, "dashboard.html", {"user": request.user, "artigos": artigos})


# -------------------------
# AUTH API (SPA) - COM CSRF ATIVO
# -------------------------
# IMPORTANTE: Para o frontend SPA funcionar com CSRF:
# 1. Faca GET em /api/auth/csrf/ para obter o cookie csrftoken
# 2. Envie o header X-CSRFToken em toda request POST/PUT/PATCH/DELETE
# 3. No frontend JS: document.cookie para ler o csrftoken

@require_GET
def csrf_token_view(request: HttpRequest):
    from django.middleware.csrf import get_token
    token = get_token(request)
    return JsonResponse({"csrfToken": token})


@require_http_methods(["POST"])
def login_view(request: HttpRequest):
    data = parse_json(request)
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return JsonResponse({"error": "Email e senha são obrigatórios"}, status=400)

    user = _auth_by_email_or_username(request, email=email, password=password)

    if user is None:
        logger.warning("Login falhou para: %s", email)
        return JsonResponse({"error": "Credenciais inválidas"}, status=401)

    if not getattr(user, "is_active", True):
        return JsonResponse({"error": "Usuário inativo"}, status=403)

    login(request, user)
    logger.info("Login bem-sucedido: %s", email)
    return JsonResponse({"success": True, "user": user_payload(user)}, status=200)


@require_http_methods(["POST"])
def logout_view(request: HttpRequest):
    logout(request)
    return JsonResponse({"success": True}, status=200)


@require_http_methods(["GET"])
def current_user_view(request: HttpRequest):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Não autenticado"}, status=401)
    return JsonResponse(user_payload(request.user), status=200)


@require_http_methods(["POST"])
def register_view(request: HttpRequest):
    data = parse_json(request)
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    name = (data.get("name") or "").strip()[:150]

    if not email or not password:
        return JsonResponse({"error": "Email e senha são obrigatórios"}, status=400)

    if len(password) < 6:
        return JsonResponse({"error": "Senha deve ter no mínimo 6 caracteres"}, status=400)

    if UserModel.objects.filter(email__iexact=email).exists():
        return JsonResponse({"error": "Usuário já existe"}, status=400)

    user = UserModel.objects.create_user(
        username=email,
        email=email,
        password=password,
        first_name=name,
    )

    login(request, user)
    logger.info("Novo cadastro: %s", email)
    return JsonResponse({"success": True, "user": user_payload(user)}, status=201)


# -------------------------
# APIs REAIS (conectadas ao banco)
# -------------------------

@login_required
@require_http_methods(["GET"])
def evaluators_view(request: HttpRequest):
    avaliadores = UserModel.objects.filter(
        tipo_usuario="avaliador",
        is_active=True
    ).select_related("perfil").order_by("first_name", "last_name")

    result = []
    for u in avaliadores:
        perfil = getattr(u, "perfil", None)
        result.append({
            "id": str(u.id),
            "name": u.get_full_name() or u.username,
            "email": u.email,
            "institution": getattr(perfil, "formacao", "") if perfil else "",
            "role": "avaliador",
            "is_active": u.is_active,
        })

    return JsonResponse(result, safe=False, status=200)


@login_required
@require_http_methods(["GET", "POST"])
def articles_view(request: HttpRequest):
    if request.method == "GET":
        artigos = Artigo.objects.filter(autor=request.user).order_by("-data_submissao")
        result = []
        for a in artigos:
            result.append({
                "id": str(a.id),
                "title": a.titulo,
                "abstract": a.resumo[:200] if a.resumo else "",
                "norm": a.norma,
                "status": a.status,
                "author": request.user.get_full_name() or request.user.username,
                "created_at": a.data_submissao.isoformat() if a.data_submissao else "",
                "has_pdf": bool(a.arquivo_pdf),
            })
        return JsonResponse(result, safe=False, status=200)

    data = parse_json(request)
    titulo = (data.get("title") or data.get("titulo") or "").strip()
    resumo = (data.get("abstract") or data.get("resumo") or "").strip()
    norma = (data.get("norm") or data.get("norma") or "ABNT").strip().upper()

    if not titulo:
        return JsonResponse({"error": "Título é obrigatório"}, status=400)
    if not resumo:
        return JsonResponse({"error": "Resumo é obrigatório"}, status=400)
    if len(titulo) > 255:
        return JsonResponse({"error": "Título deve ter no máximo 255 caracteres"}, status=400)
    if norma not in ("ABNT", "APA"):
        norma = "ABNT"

    artigo = Artigo.objects.create(
        titulo=titulo,
        resumo=resumo,
        norma=norma,
        autor=request.user,
        status="pendente",
    )

    logger.info("Artigo criado: %s por %s", artigo.id, request.user.email)
    return JsonResponse({
        "success": True,
        "message": "Artigo criado com sucesso",
        "id": str(artigo.id),
    }, status=201)


@login_required
@require_http_methods(["GET"])
def article_detail_view(request: HttpRequest, artigo_id: int):
    try:
        artigo = Artigo.objects.get(id=artigo_id)
    except Artigo.DoesNotExist:
        return JsonResponse({"error": "Artigo não encontrado"}, status=404)

    if artigo.autor != request.user and not request.user.is_staff:
        is_avaliador = Avaliacao.objects.filter(
            artigo=artigo, avaliador=request.user
        ).exists()
        if not is_avaliador:
            return JsonResponse({"error": "Sem permissão"}, status=403)

    return JsonResponse({
        "id": str(artigo.id),
        "title": artigo.titulo,
        "abstract": artigo.resumo,
        "norm": artigo.norma,
        "status": artigo.status,
        "author": artigo.autor.get_full_name() or artigo.autor.username,
        "author_id": str(artigo.autor.id),
        "created_at": artigo.data_submissao.isoformat() if artigo.data_submissao else "",
        "has_pdf": bool(artigo.arquivo_pdf),
    }, status=200)


@login_required
@require_http_methods(["GET", "POST"])
def events_view(request: HttpRequest):
    try:
        from core.models import Congresso
    except ImportError:
        return JsonResponse({"error": "Módulo de congressos não disponível"}, status=500)

    if request.method == "GET":
        congressos = Congresso.objects.filter(
            ativo=True
        ).order_by("-data_inicio")

        result = []
        for c in congressos:
            result.append({
                "id": str(c.id),
                "title": c.titulo,
                "slug": c.slug,
                "description": getattr(c, "descricao", "") or "",
                "start_date": c.data_inicio.isoformat() if getattr(c, "data_inicio", None) else "",
                "end_date": c.data_fim.isoformat() if getattr(c, "data_fim", None) else "",
                "status": getattr(c, "status", "rascunho"),
                "location": getattr(c, "local", "") or "",
            })
        return JsonResponse(result, safe=False, status=200)

    if not request.user.is_staff:
        return JsonResponse({"error": "Apenas organizadores podem criar eventos"}, status=403)

    data = parse_json(request)
    return JsonResponse({"success": True, "message": "Use o painel administrativo para criar eventos"}, status=200)


@login_required
@require_http_methods(["GET", "PUT", "PATCH"])
def user_profile_view(request: HttpRequest):
    user = request.user

    if request.method == "GET":
        perfil = getattr(user, "perfil", None)
        return JsonResponse(
            {
                "id": str(user.id),
                "name": user.get_full_name() or user.username,
                "email": user.email or "",
                "phone": "",
                "institution": getattr(perfil, "formacao", "") if perfil else "",
                "bio": "",
                "role": getattr(user, "tipo_usuario", "autor"),
                "is_active": bool(user.is_active),
                "created_at": user.date_joined.isoformat() if user.date_joined else "",
                "documento": getattr(perfil, "documento", "") if perfil else "",
                "cidade": getattr(perfil, "cidade", "") if perfil else "",
                "estado": getattr(perfil, "estado", "") if perfil else "",
            },
            status=200,
        )

    data = parse_json(request)

    new_name = data.get("name")
    if new_name is not None:
        name_clean = str(new_name).strip()[:150]
        if not name_clean:
            return JsonResponse({"error": "Nome não pode ser vazio"}, status=400)
        parts = name_clean.split(" ", 1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ""
        user.save(update_fields=["first_name", "last_name"])

    return JsonResponse({"success": True, "message": "Perfil atualizado com sucesso"}, status=200)


# -------------------------
# Avaliacoes do usuario logado
# -------------------------

@login_required
@require_http_methods(["GET"])
def my_reviews_view(request: HttpRequest):
    avaliacoes = Avaliacao.objects.filter(
        avaliador=request.user
    ).select_related("artigo").order_by("-data_avaliacao")

    result = []
    for av in avaliacoes:
        result.append({
            "id": str(av.id),
            "article_id": str(av.artigo.id),
            "article_title": av.artigo.titulo,
            "nota": str(av.nota),
            "comentario": av.comentario[:200] if av.comentario else "",
            "data_avaliacao": av.data_avaliacao.isoformat() if av.data_avaliacao else "",
        })

    return JsonResponse(result, safe=False, status=200)


# -------------------------
# Estatisticas do dashboard
# -------------------------

@login_required
@require_http_methods(["GET"])
def dashboard_stats_view(request: HttpRequest):
    user = request.user
    tipo = getattr(user, "tipo_usuario", "autor")

    stats = {
        "role": tipo,
        "total_artigos": 0,
        "artigos_pendentes": 0,
        "artigos_aprovados": 0,
        "artigos_rejeitados": 0,
        "artigos_em_avaliacao": 0,
        "total_avaliacoes": 0,
    }

    if tipo in ("autor", "admin"):
        artigos = Artigo.objects.filter(autor=user)
        stats["total_artigos"] = artigos.count()
        stats["artigos_pendentes"] = artigos.filter(status="pendente").count()
        stats["artigos_aprovados"] = artigos.filter(status="aprovado").count()
        stats["artigos_rejeitados"] = artigos.filter(status="rejeitado").count()
        stats["artigos_em_avaliacao"] = artigos.filter(status="em_avaliacao").count()

    if tipo in ("avaliador", "admin"):
        stats["total_avaliacoes"] = Avaliacao.objects.filter(avaliador=user).count()

    if tipo == "admin" or user.is_staff:
        stats["total_artigos_plataforma"] = Artigo.objects.count()
        stats["total_usuarios"] = UserModel.objects.filter(is_active=True).count()

    return JsonResponse(stats, status=200)


# -------------------------
# Healthcheck
# -------------------------

@require_http_methods(["GET"])
def healthcheck(_request: HttpRequest):
    return JsonResponse({"ok": True, "ts": now().isoformat()}, status=200)