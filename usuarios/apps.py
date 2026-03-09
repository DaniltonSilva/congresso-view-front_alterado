# usuarios/apps.py
from __future__ import annotations

from django.apps import AppConfig

class UsuariosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "usuarios"
    verbose_name = "Usuários"

    def ready(self):
        try:
            from . import signals  # noqa
        except Exception:
            # não impede o boot
            pass