"""
WSGI config for viewcongresso project.

Exponibiliza a aplicação WSGI como ``application``.
Use com servidores WSGI (ex.: Gunicorn) ou o runserver do Django.
"""

import os
import sys
from django.core.wsgi import get_wsgi_application

# Defina DJANGO_SETTINGS_MODULE apenas se ainda não estiver definida
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "viewcongresso.settings")

# Log opcional de inicialização (evita poluir logs em produção)
if os.getenv("WSGI_LOG_STARTUP", "0").lower() in {"1", "true", "yes", "on"}:
    print("[WSGI] Iniciando aplicação...", file=sys.stderr)
    print(f"[WSGI] Usando settings: {os.environ.get('DJANGO_SETTINGS_MODULE')}", file=sys.stderr)

try:
    application = get_wsgi_application()
    if os.getenv("WSGI_LOG_STARTUP", "0").lower() in {"1", "true", "yes", "on"}:
        print("[WSGI] Aplicação WSGI carregada com sucesso.", file=sys.stderr)
except Exception as exc:
    # Mostra erro no stderr, útil para diagnósticos no Gunicorn (journalctl)
    print(f"[WSGI] ERRO ao carregar a aplicação: {exc}", file=sys.stderr)
    raise
