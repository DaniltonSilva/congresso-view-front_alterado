# eventos/admin.py
from __future__ import annotations

from django.contrib import admin
from django.apps import apps


def safe_register(model_label: str):
    try:
        model = apps.get_model(model_label)
    except LookupError:
        return None
    try:
        admin.site.register(model)
    except admin.sites.AlreadyRegistered:
        pass
    return model


# Registra de forma “blindada” (não quebra o boot se mudar nome/campos)
safe_register("eventos.Congresso")
safe_register("eventos.LinhaPesquisa")
safe_register("eventos.SubmissaoArtigo")
safe_register("eventos.AvaliacaoArtigo")
safe_register("eventos.Palestrante")
safe_register("eventos.Sessao")
safe_register("eventos.Palestra")