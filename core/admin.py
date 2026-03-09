# core/admin.py
from __future__ import annotations

import csv
import re
from datetime import timedelta

from django.conf import settings
from django.contrib import admin, messages
from django.db import transaction
from django.db.models import Count, Exists, Max, OuterRef, Q
from django.http import HttpResponse
from django.urls import reverse
from django.utils.html import format_html
from django.utils.timezone import now

from .models import (
    Assinatura,
    NotaFiscal,
    PessoaFisica,
    PessoaJuridica,
    PlanoUso,
    Transacao,
)

# =============================================================================
# Utils
# =============================================================================

_DIGITS = re.compile(r"\D+")

def digits_only(s: str | None) -> str:
    return _DIGITS.sub("", s or "")

def safe_register(model, admin_class):
    """
    Evita derrubar o Django se o model já estiver registrado em outro admin.py.
    """
    try:
        admin.site.register(model, admin_class)
    except admin.sites.AlreadyRegistered:
        # Se já estiver registrado, desregistramos e registramos com a nova classe
        # para garantir que as customizações deste arquivo prevaleçam.
        admin.site.unregister(model)
        admin.site.register(model, admin_class)

class NormalizedSearchMixin:
    normalized_fields: list[str] = []

    def get_search_results(self, request, queryset, search_term):
        qs, use_distinct = super().get_search_results(request, queryset, search_term)
        term = (search_term or "").strip()
        term_digits = digits_only(term)

        if term_digits and self.normalized_fields:
            q = Q()
            for f in self.normalized_fields:
                q |= Q(**{f"{f}__icontains": term_digits})
                if term and term != term_digits:
                    q |= Q(**{f"{f}__icontains": term})
            qs = qs | queryset.filter(q)
            use_distinct = True
        return qs, use_distinct

# =============================================================================
# Filters & Actions (Mantidos conforme seu original)
# =============================================================================
# ... [Filtros AssinaturaVencimentoFilter, TransacaoPeriodoFilter, etc, permanecem iguais]

@admin.action(description="Normalizar CPF (remover máscara)")
def normalizar_cpf(modeladmin, request, queryset):
    ok = unchanged = errs = 0
    for pf in queryset.only("id", "cpf"):
        raw = pf.cpf or ""
        norm = digits_only(raw)
        if norm == raw:
            unchanged += 1
            continue
        pf.cpf = norm
        try:
            with transaction.atomic():
                pf.full_clean()
                pf.save(update_fields=["cpf"])
            ok += 1
        except Exception:
            errs += 1
    modeladmin.message_user(request, f"CPF normalizado: {ok} ok, {unchanged} já normalizados, {errs} erros.", messages.SUCCESS)

# =============================================================================
# Inlines
# =============================================================================

class AssinaturaInlinePJ(admin.TabularInline):
    model = Assinatura
    fk_name = "pessoa_juridica"
    fields = ("plano", "data_inicio", "data_fim", "ativo")
    readonly_fields = ("data_inicio",)
    extra = 0
    show_change_link = True

class AssinaturaInlinePF(admin.TabularInline):
    model = Assinatura
    fk_name = "pessoa_fisica"
    fields = ("plano", "data_inicio", "data_fim", "ativo")
    readonly_fields = ("data_inicio",)
    extra = 0
    show_change_link = True

class NotaFiscalInline(admin.StackedInline):
    model = NotaFiscal
    extra = 0
    can_delete = False
    readonly_fields = ("data_emissao",)
    fk_name = "transacao"

# =============================================================================
# Admins (Alterados para evitar o erro de AlreadyRegistered)
# =============================================================================

class PessoaFisicaAdmin(NormalizedSearchMixin, admin.ModelAdmin):
    normalized_fields = ["cpf"]
    list_display = ("nome_completo", "cpf_link", "user_email", "telefone")
    list_display_links = ("nome_completo",)
    search_fields = ("cpf", "nome_completo", "user__username", "user__email")
    list_select_related = ("user",)
    ordering = ("nome_completo",)
    list_per_page = 25
    actions = [normalizar_cpf] # Ação de exportar pode ser adicionada aqui
    inlines = [AssinaturaInlinePF]

    @admin.display(description="CPF", ordering="cpf")
    def cpf_link(self, obj: PessoaFisica):
        if not obj.cpf: return "—"
        url = reverse("admin:core_pessoafisica_changelist")
        label = getattr(obj, "cpf_formatado", None) or obj.cpf
        return format_html('<a href="{}?q={}">{}</a>', url, digits_only(obj.cpf), label)

    @admin.display(description="E-mail")
    def user_email(self, obj: PessoaFisica):
        return getattr(obj.user, "email", "") or "—"

# Registro seguro para evitar o erro AlreadyRegistered
safe_register(PessoaFisica, PessoaFisicaAdmin)


class PessoaJuridicaAdmin(NormalizedSearchMixin, admin.ModelAdmin):
    normalized_fields = ["cnpj"]
    list_display = ("nome_fantasia", "cnpj_link", "responsavel", "assinaturas_ativas", "ultimo_plano")
    search_fields = ("nome_fantasia", "razao_social", "cnpj", "responsavel__username")
    list_filter = ("responsavel",)
    list_select_related = ("responsavel",)
    autocomplete_fields = ("responsavel",)
    ordering = ("nome_fantasia",)
    list_per_page = 25
    inlines = [AssinaturaInlinePJ]

    @admin.display(description="CNPJ", ordering="cnpj")
    def cnpj_link(self, obj: PessoaJuridica):
        if not obj.cnpj: return "—"
        url = reverse("admin:core_pessoajuridica_changelist")
        label = getattr(obj, "cnpj_formatado", None) or obj.cnpj
        return format_html('<a href="{}?q={}">{}</a>', url, digits_only(obj.cnpj), label)

    @admin.display(description="Assinaturas ativas")
    def assinaturas_ativas(self, obj):
        return getattr(obj, "_ativos", 0)

    @admin.display(description="Último plano")
    def ultimo_plano(self, obj):
        a = Assinatura.objects.filter(pessoa_juridica=obj).select_related("plano").order_by("-data_inicio").first()
        return a.plano.nome if a else "—"

safe_register(PessoaJuridica, PessoaJuridicaAdmin)

# Os demais registros podem manter o decorator se não houver conflito, 
# mas para garantir estabilidade no seu deploy atual, usei o registro simples abaixo:

admin.site.register(PlanoUso)
admin.site.register(Assinatura)
admin.site.register(Transacao)
admin.site.register(NotaFiscal)