# viewcongresso/auth_supabase.py
from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, Optional

import jwt
import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.backends import BaseBackend

logger = logging.getLogger(__name__)
User = get_user_model()

# ---- Config via settings/.env ----
SUPABASE_URL: str = (getattr(settings, "SUPABASE_URL", "") or "").rstrip("/")
SUPABASE_ANON_KEY: str = getattr(settings, "SUPABASE_ANON_KEY", "") or ""
SUPABASE_AUDIENCE: str = getattr(settings, "SUPABASE_AUDIENCE", "authenticated")

# Validação local (opcional)
SUPABASE_JWT_SECRET: str = getattr(settings, "SUPABASE_JWT_SECRET", "") or ""  # HS256 (raramente usado)
JWKS_URL: Optional[str] = f"{SUPABASE_URL}/auth/v1/.well-known/jwks.json" if SUPABASE_URL else None

# ---- Cache simples para JWKS (evita fetch a cada request) ----
_JWKS_CACHE: Dict[str, Any] = {"keys": None, "ts": 0.0, "ttl": 300.0}  # 5 min


def _get_jwks() -> Optional[dict]:
    """Busca JWKS do Supabase e faz cache por alguns minutos."""
    if not JWKS_URL:
        return None
    now = time.time()
    if _JWKS_CACHE["keys"] and (now - _JWKS_CACHE["ts"] < _JWKS_CACHE["ttl"]):
        return _JWKS_CACHE["keys"]
    try:
        resp = requests.get(JWKS_URL, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        _JWKS_CACHE.update({"keys": data, "ts": now})
        return data
    except Exception as exc:
        logger.debug("Supabase JWKS fetch failed: %s", exc)
        return None


def _decode_with_jwks(token: str) -> Optional[dict]:
    """Tenta validar via JWKS (RS256)."""
    jwks = _get_jwks()
    if not jwks:
        return None
    try:
        headers = jwt.get_unverified_header(token)
        kid = headers.get("kid")
        key = None
        for k in jwks.get("keys", []):
            if k.get("kid") == kid:
                key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(k))
                break
        if not key:
            return None
        return jwt.decode(
            token,
            key=key,
            algorithms=["RS256"],
            audience=SUPABASE_AUDIENCE,
            options={"require": ["exp", "iat"]},
        )
    except Exception as exc:
        logger.debug("JWKS decode failed: %s", exc)
        return None


def _decode_with_hs256(token: str) -> Optional[dict]:
    """Fallback: validação HS256 com SUPABASE_JWT_SECRET (se fornecido)."""
    if not SUPABASE_JWT_SECRET:
        return None
    try:
        return jwt.decode(
            token,
            key=SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience=SUPABASE_AUDIENCE,
            options={"require": ["exp", "iat"]},
        )
    except Exception as exc:
        logger.debug("HS256 decode failed: %s", exc)
        return None


def _fetch_user_via_api(token: str) -> Optional[dict]:
    """
    Preferido: consulta o usuário via API do Supabase.
    Requer SUPABASE_URL e SUPABASE_ANON_KEY.
    """
    if not (SUPABASE_URL and SUPABASE_ANON_KEY):
        return None
    url = f"{SUPABASE_URL}/auth/v1/user"
    headers = {
        "Authorization": f"Bearer {token}",
        "apikey": SUPABASE_ANON_KEY,
    }
    try:
        r = requests.get(url, headers=headers, timeout=5)
        if r.status_code == 200:
            return r.json()
        logger.debug("Supabase user API non-200: %s %s", r.status_code, r.text[:200])
        return None
    except requests.RequestException as exc:
        logger.debug("Supabase user API request failed: %s", exc)
        return None


def _normalize_claims_from_api(data: dict) -> dict:
    """Normaliza o JSON da API para um formato próximo ao payload do JWT."""
    return {
        "sub": data.get("id"),
        "email": data.get("email"),
        "user_metadata": data.get("user_metadata") or {},
        "app_metadata": data.get("app_metadata") or {},
    }


def _extract_identity(payload: dict) -> tuple[Optional[str], Optional[str], dict]:
    """Extrai sub (id), email e metadados do payload/claims."""
    sub = payload.get("sub") or payload.get("user_id")
    email = payload.get("email") or (payload.get("user_metadata") or {}).get("email")
    metadata = payload.get("user_metadata") or {}
    return sub, email, metadata


class SupabaseBackend(BaseBackend):
    """
    Backend de autenticação para tokens emitidos pelo Supabase.

    Estratégia:
      1) Verificar token via API /auth/v1/user (Bearer + apikey)  ✅
      2) Fallback: validar localmente via JWKS (RS256)
      3) Fallback: validar localmente via HS256 (SUPABASE_JWT_SECRET)

    Em sucesso, faz get_or_create do usuário local por e-mail e atualiza nomes se disponíveis.
    Não cria sessão; retorno é usado pelo middleware passivo.
    """

    def authenticate(self, request, token: Optional[str] = None, **kwargs) -> Optional[User]:
        if not token:
            return None

        claims: Optional[dict] = None

        # 1) Preferir API do Supabase (você já tem URL/ANON_KEY no .env)
        data = _fetch_user_via_api(token)
        if data:
            claims = _normalize_claims_from_api(data)

        # 2) Fallback: validação local RS256 (JWKS)
        if not claims:
            claims = _decode_with_jwks(token)

        # 3) Fallback: validação local HS256 (raro)
        if not claims:
            claims = _decode_with_hs256(token)

        if not claims:
            logger.debug("SupabaseBackend: token inválido ou não verificável.")
            return None

        sub, email, meta = _extract_identity(claims)
        if not email:
            logger.debug("SupabaseBackend: email ausente no token/claims.")
            return None

        # Monta defaults conforme seu modelo (usuarios.Usuario)
        first_name = meta.get("name") or meta.get("full_name") or meta.get("first_name") or ""
        last_name = meta.get("last_name") or ""

        defaults: Dict[str, Any] = {"is_active": True}
        if hasattr(User, "first_name"):
            defaults["first_name"] = first_name[:150]
        if hasattr(User, "last_name"):
            defaults["last_name"] = last_name[:150]

        # get_or_create por e-mail (estratégia mais estável no seu projeto)
        try:
            user, created = User._default_manager.get_or_create(
                email=email,
                defaults={
                    **defaults,
                    # Se seu modelo exige username, derive do email:
                    **({"username": email.split("@")[0][:150]} if hasattr(User, "username") else {}),
                },
            )
            # Atualiza nomes se já existia
            dirty = False
            if hasattr(user, "first_name") and first_name and user.first_name != first_name:
                user.first_name = first_name[:150]; dirty = True
            if hasattr(user, "last_name") and last_name and user.last_name != last_name:
                user.last_name = last_name[:150]; dirty = True
            if dirty:
                fields = [f for f in ["first_name", "last_name"] if hasattr(user, f)]
                user.save(update_fields=fields)

            return user

        except Exception as exc:
            logger.error("SupabaseBackend: erro criando/obtendo usuário (%s)", exc)
            return None

    def get_user(self, user_id: Any) -> Optional[User]:
        try:
            return User._default_manager.get(pk=user_id)
        except User.DoesNotExist:
            return None