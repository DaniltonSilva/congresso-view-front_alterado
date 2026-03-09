#!/usr/bin/env python
"""
Django's command-line utility for administrative tasks.

- Carrega .env (opcional, controlado por DJANGO_READ_DOTENV).
- Respeita DJANGO_SETTINGS_MODULE do ambiente; fallback para viewcongresso.settings.
- Loga o settings em stderr somente quando MANAGE_VERBOSE=1.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def _truthy(val: str | None, default: bool = True) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def _load_dotenv_if_enabled() -> None:
    """Carrega .env usando python-dotenv, se disponível e habilitado."""
    if not _truthy(os.getenv("DJANGO_READ_DOTENV"), default=True):
        return
    try:
        from dotenv import load_dotenv, find_dotenv  # type: ignore
    except Exception:
        return
    # procura .env a partir deste arquivo para cima
    env_path = find_dotenv(usecwd=True)
    if env_path:
        load_dotenv(dotenv_path=env_path, override=False)


def main() -> None:
    """Ponto de entrada do utilitário de linha de comando do Django."""
    _load_dotenv_if_enabled()

    default_settings = "viewcongresso.settings"
    settings_module = os.getenv("DJANGO_SETTINGS_MODULE", default_settings)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module)

    if _truthy(os.getenv("MANAGE_VERBOSE"), default=False):
        print(f"[manage.py] Using settings: {settings_module}", file=sys.stderr)

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        msg = (
            "Não foi possível importar o Django.\n"
            "Verifique se o pacote está instalado e visível no PYTHONPATH.\n"
            "Em Docker, confirme se o build instalou os requirements."
        )
        raise ImportError(msg) from exc

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()