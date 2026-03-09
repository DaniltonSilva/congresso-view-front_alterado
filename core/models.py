# core/models.py
from __future__ import annotations

import re
from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils.text import slugify

# -----------------------------------------------------------------------------
# Utilitários (normalização / documentos BR)
# -----------------------------------------------------------------------------
_DIGITS = re.compile(r"\D+")


def digits_only(s: str | None) -> str:
    return _DIGITS.sub("", s or "")


def _all_equal(d: str) -> bool:
    return len(d) > 0 and d == d[0] * len(d)


def validar_cpf(cpf: str | None) -> str:
    """
    Valida CPF com dígitos verificadores.
    Retorna CPF somente com dígitos se ok; levanta ValidationError se inválido.
    """
    d = digits_only(cpf)
    if not d:
        return ""
    if len(d) != 11:
        raise ValidationError("CPF deve conter 11 dígitos.")
    if _all_equal(d):
        raise ValidationError("CPF inválido.")

    nums = list(map(int, d))

    # 1º dígito
    s1 = sum(nums[i] * (10 - i) for i in range(9))
    dv1 = (s1 * 10) % 11
    dv1 = 0 if dv1 == 10 else dv1

    # 2º dígito
    s2 = sum(nums[i] * (11 - i) for i in range(10))
    dv2 = (s2 * 10) % 11
    dv2 = 0 if dv2 == 10 else dv2

    if dv1 != nums[9] or dv2 != nums[10]:
        raise ValidationError("CPF inválido.")

    return d


def validar_cnpj(cnpj: str | None) -> str:
    """
    Valida CNPJ com dígitos verificadores.
    Retorna CNPJ somente com dígitos se ok; levanta ValidationError se inválido.
    """
    d = digits_only(cnpj)
    if not d:
        return ""
    if len(d) != 14:
        raise ValidationError("CNPJ deve conter 14 dígitos.")
    if _all_equal(d):
        raise ValidationError("CNPJ inválido.")

    nums = list(map(int, d))

    def calc_dv(base: list[int], pesos: list[int]) -> int:
        s = sum(a * b for a, b in zip(base, pesos))
        r = s % 11
        return 0 if r < 2 else 11 - r

    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

    dv1 = calc_dv(nums[:12], pesos1)
    dv2 = calc_dv(nums[:12] + [dv1], pesos2)

    if dv1 != nums[12] or dv2 != nums[13]:
        raise ValidationError("CNPJ inválido.")

    return d


def format_cpf(cpf: str | None) -> str:
    d = digits_only(cpf)
    return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:11]}" if len(d) == 11 else (cpf or "")


def format_cnpj(cnpj: str | None) -> str:
    d = digits_only(cnpj)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:14]}" if len(d) == 14 else (cnpj or "")


# -----------------------------------------------------------------------------
# Choices (Formação)
# -----------------------------------------------------------------------------
class FormacaoChoices(models.TextChoices):
    ENSINO_MEDIO = "ensino_medio", "Ensino médio"
    GRADUACAO = "graduacao", "Graduação"
    POS_GRADUACAO = "pos_graduacao", "Pós-graduação"
    MESTRADO = "mestrado", "Mestrado"
    DOUTORADO = "doutorado", "Doutorado"


# -----------------------------------------------------------------------------
# Congresso (FONTE DE VERDADE do multi-evento)
# -----------------------------------------------------------------------------
class Congresso(models.Model):
    """
    Modelo oficial do evento/congresso.
    Tudo que for Artigo/Avaliação/Certificado/Pagamento deve apontar para cá.
    """

    nome = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True, db_index=True)

    # identidade visual / landing
    titulo_home = models.CharField(max_length=220, blank=True)
    subtitulo_home = models.CharField(max_length=255, blank=True)
    banner = models.ImageField(upload_to="congressos/banners/", blank=True, null=True)
    logo = models.ImageField(upload_to="congressos/logos/", blank=True, null=True)

    # datas e local (opcional, mas ajuda a montar landing tipo Even3)
    data_inicio = models.DateField(blank=True, null=True)
    data_fim = models.DateField(blank=True, null=True)
    cidade = models.CharField(max_length=120, blank=True)
    estado = models.CharField(max_length=2, blank=True)
    modalidade = models.CharField(max_length=80, blank=True)  # presencial/online/híbrido

    # configuração (flexibilidade para o organizador)
    ativo = models.BooleanField(default=True)
    publicado = models.BooleanField(default=False)  # se aparece publicamente
    ordem = models.PositiveIntegerField(default=0)

    # organizador/diretor responsável (você pode evoluir p/ M2M com permissões)
    diretor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="congressos_dirigidos",
    )

    class Meta:
        ordering = ["-ativo", "ordem", "-id"]
        verbose_name = "Congresso"
        verbose_name_plural = "Congressos"
        indexes = [
            models.Index(fields=["slug"]),
            models.Index(fields=["ativo", "publicado"]),
        ]

    def clean(self):
        self.nome = (self.nome or "").strip()
        self.slug = (self.slug or "").strip()

        if not self.slug and self.nome:
            self.slug = slugify(self.nome)

        if self.estado:
            self.estado = self.estado.strip().upper()
            if len(self.estado) != 2:
                raise ValidationError({"estado": "UF deve ter 2 letras (ex.: MG, SP)."})
        if self.data_inicio and self.data_fim and self.data_fim < self.data_inicio:
            raise ValidationError({"data_fim": "Data fim não pode ser menor que data início."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.nome


# -----------------------------------------------------------------------------
# Pessoas / Organizações
# -----------------------------------------------------------------------------
class PessoaFisica(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pessoa_fisica",
    )

    # opcional: se não preencher, usamos o nome do usuário
    nome_completo = models.CharField(max_length=255, blank=True)

    cpf = models.CharField(max_length=14, unique=True, db_index=True)

    telefone = models.CharField(max_length=20, blank=True)

    # novos campos (Even3-like)
    data_nascimento = models.DateField(blank=True, null=True)
    formacao = models.CharField(max_length=30, choices=FormacaoChoices.choices, blank=True)

    # endereço estruturado
    cep = models.CharField(max_length=9, blank=True)
    logradouro = models.CharField(max_length=255, blank=True)
    numero = models.CharField(max_length=30, blank=True)
    complemento = models.CharField(max_length=120, blank=True)
    bairro = models.CharField(max_length=120, blank=True)
    cidade = models.CharField(max_length=120, blank=True)
    estado = models.CharField(max_length=2, blank=True)

    # compatibilidade (se você ainda usa “endereco” texto)
    endereco = models.TextField(blank=True)

    class Meta:
        ordering = ["nome_completo", "id"]
        verbose_name = "Pessoa Física"
        verbose_name_plural = "Pessoas Físicas"
        indexes = [
            models.Index(fields=["cpf"]),
            models.Index(fields=["user"]),
        ]

    def clean(self):
        self.nome_completo = (self.nome_completo or "").strip()

        # CPF validado de verdade
        try:
            self.cpf = validar_cpf(self.cpf)
        except ValidationError as e:
            raise ValidationError({"cpf": e.messages[0]})

        self.telefone = (self.telefone or "").strip()
        self.cep = digits_only(self.cep)
        if self.cep and len(self.cep) != 8:
            raise ValidationError({"cep": "CEP deve conter 8 dígitos."})

        self.logradouro = (self.logradouro or "").strip()
        self.numero = (self.numero or "").strip()
        self.complemento = (self.complemento or "").strip()
        self.bairro = (self.bairro or "").strip()
        self.cidade = (self.cidade or "").strip()
        self.estado = (self.estado or "").strip().upper()
        if self.estado and len(self.estado) != 2:
            raise ValidationError({"estado": "UF deve ter 2 letras (ex.: MG, SP)."})

        # checagem leve de data (sem ser invasiva)
        if self.data_nascimento and self.data_nascimento > date.today():
            raise ValidationError({"data_nascimento": "Data de nascimento não pode ser no futuro."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    @property
    def cpf_formatado(self) -> str:
        return format_cpf(self.cpf)

    @property
    def nome_display(self) -> str:
        return (
            self.nome_completo
            or self.user.get_full_name()
            or getattr(self.user, "first_name", "")
            or self.user.username
        )

    def __str__(self) -> str:
        return f"{self.nome_display} ({self.cpf_formatado})"


class PessoaJuridica(models.Model):
    nome_fantasia = models.CharField(max_length=255)
    razao_social = models.CharField(max_length=255)
    cnpj = models.CharField(max_length=18, unique=True, db_index=True)

    telefone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)

    # endereço estruturado
    cep = models.CharField(max_length=9, blank=True)
    logradouro = models.CharField(max_length=255, blank=True)
    numero = models.CharField(max_length=30, blank=True)
    complemento = models.CharField(max_length=120, blank=True)
    bairro = models.CharField(max_length=120, blank=True)
    cidade = models.CharField(max_length=120, blank=True)
    estado = models.CharField(max_length=2, blank=True)

    # compatibilidade (campo antigo)
    endereco = models.TextField(blank=True)

    responsavel = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pjs_responsavel",
    )

    class Meta:
        ordering = ["nome_fantasia", "id"]
        verbose_name = "Pessoa Jurídica"
        verbose_name_plural = "Pessoas Jurídicas"
        indexes = [
            models.Index(fields=["cnpj"]),
            models.Index(fields=["responsavel"]),
        ]

    def clean(self):
        self.nome_fantasia = (self.nome_fantasia or "").strip()
        self.razao_social = (self.razao_social or "").strip()
        self.email = (self.email or "").strip().lower()

        try:
            self.cnpj = validar_cnpj(self.cnpj)
        except ValidationError as e:
            raise ValidationError({"cnpj": e.messages[0]})

        self.telefone = (self.telefone or "").strip()
        self.cep = digits_only(self.cep)
        if self.cep and len(self.cep) != 8:
            raise ValidationError({"cep": "CEP deve conter 8 dígitos."})

        self.logradouro = (self.logradouro or "").strip()
        self.numero = (self.numero or "").strip()
        self.complemento = (self.complemento or "").strip()
        self.bairro = (self.bairro or "").strip()
        self.cidade = (self.cidade or "").strip()
        self.estado = (self.estado or "").strip().upper()
        if self.estado and len(self.estado) != 2:
            raise ValidationError({"estado": "UF deve ter 2 letras (ex.: MG, SP)."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    @property
    def cnpj_formatado(self) -> str:
        return format_cnpj(self.cnpj)

    def __str__(self) -> str:
        return f"{self.nome_fantasia} ({self.cnpj_formatado})"


# -----------------------------------------------------------------------------
# Planos / Assinaturas
# -----------------------------------------------------------------------------
class PlanoUso(models.Model):
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True)
    preco = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    duracao_dias = models.PositiveIntegerField(default=30)

    inclui_pagamentos = models.BooleanField(default=False)
    inclui_avaliacoes = models.BooleanField(default=True)

    class Meta:
        ordering = ["preco", "nome"]
        verbose_name = "Plano de Uso"
        verbose_name_plural = "Planos de Uso"

    def __str__(self):
        return self.nome


class Assinatura(models.Model):
    pessoa_juridica = models.ForeignKey(
        PessoaJuridica, on_delete=models.CASCADE, related_name="assinaturas",
        null=True, blank=True
    )
    pessoa_fisica = models.ForeignKey(
        PessoaFisica, on_delete=models.CASCADE, related_name="assinaturas",
        null=True, blank=True
    )
    plano = models.ForeignKey(PlanoUso, on_delete=models.PROTECT, related_name="assinaturas")
    data_inicio = models.DateField(auto_now_add=True)
    data_fim = models.DateField(blank=True, null=True)
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["-data_inicio"]
        verbose_name = "Assinatura"
        verbose_name_plural = "Assinaturas"
        constraints = [
            models.CheckConstraint(
                name="assinatura_entidade_exatamente_uma",
                check=(
                    (Q(pessoa_juridica__isnull=False) & Q(pessoa_fisica__isnull=True)) |
                    (Q(pessoa_juridica__isnull=True) & Q(pessoa_fisica__isnull=False))
                ),
            ),
            models.UniqueConstraint(
                fields=["pessoa_juridica", "plano"],
                condition=Q(ativo=True, pessoa_juridica__isnull=False),
                name="uniq_assinatura_ativa_pj_plano",
            ),
            models.UniqueConstraint(
                fields=["pessoa_fisica", "plano"],
                condition=Q(ativo=True, pessoa_fisica__isnull=False),
                name="uniq_assinatura_ativa_pf_plano",
            ),
        ]
        indexes = [
            models.Index(fields=["pessoa_juridica", "ativo"]),
            models.Index(fields=["pessoa_fisica", "ativo"]),
        ]

    def clean(self):
        pj = self.pessoa_juridica_id is not None
        pf = self.pessoa_fisica_id is not None
        if pj == pf:
            raise ValidationError("Informe apenas Pessoa Jurídica OU Pessoa Física para a assinatura.")

    @property
    def entidade_nome(self):
        if self.pessoa_juridica:
            return self.pessoa_juridica.nome_fantasia
        if self.pessoa_fisica:
            return self.pessoa_fisica.nome_display
        return "—"

    @property
    def entidade_doc(self):
        if self.pessoa_juridica:
            return self.pessoa_juridica.cnpj_formatado
        if self.pessoa_fisica:
            return self.pessoa_fisica.cpf_formatado
        return "—"

    def __str__(self):
        status = "Ativa" if self.ativo else "Inativa"
        return f"{self.entidade_nome} ({self.entidade_doc}) - {self.plano.nome} ({status})"


# -----------------------------------------------------------------------------
# Financeiro
# -----------------------------------------------------------------------------
class TipoPagamento(models.TextChoices):
    BOLETO = "boleto", "Boleto"
    PIX = "pix", "PIX"
    CREDITO = "credito", "Cartão de Crédito"
    DEBITO = "debito", "Cartão de Débito"


class StatusTransacao(models.TextChoices):
    PENDENTE = "pendente", "Pendente"
    CONFIRMADO = "confirmado", "Confirmado"
    CANCELADO = "cancelado", "Cancelado"


class Transacao(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="transacoes",
    )

    # (recomendado) atrelar ao congresso quando pagamento for por evento
    congresso = models.ForeignKey(
        "core.Congresso",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transacoes",
    )

    valor = models.DecimalField(max_digits=10, decimal_places=2)
    data = models.DateTimeField(auto_now_add=True)
    tipo_pagamento = models.CharField(max_length=20, choices=TipoPagamento.choices)
    status = models.CharField(max_length=20, choices=StatusTransacao.choices, default=StatusTransacao.PENDENTE)

    class Meta:
        ordering = ["-data"]
        verbose_name = "Transação"
        verbose_name_plural = "Transações"
        indexes = [
            models.Index(fields=["usuario"]),
            models.Index(fields=["status", "data"]),
            models.Index(fields=["congresso"]),
        ]

    def __str__(self):
        user = getattr(self.usuario, "email", None) or getattr(self.usuario, "username", None) or "Usuário removido"
        return f"{user} - R$ {self.valor} - {self.get_status_display()}"


class NotaFiscal(models.Model):
    transacao = models.OneToOneField(Transacao, on_delete=models.CASCADE, related_name="nota_fiscal")
    nome_emissor = models.CharField(max_length=255)
    cnpj_emissor = models.CharField(max_length=18)
    data_emissao = models.DateField(auto_now_add=True)
    xml = models.TextField(blank=True, null=True)
    pdf = models.FileField(upload_to="notas_fiscais/", blank=True, null=True)

    class Meta:
        ordering = ["-data_emissao"]
        verbose_name = "Nota Fiscal"
        verbose_name_plural = "Notas Fiscais"
        indexes = [
            models.Index(fields=["cnpj_emissor"]),
            models.Index(fields=["data_emissao"]),
        ]

    def clean(self):
        try:
            self.cnpj_emissor = validar_cnpj(self.cnpj_emissor)
        except ValidationError as e:
            raise ValidationError({"cnpj_emissor": e.messages[0]})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    @property
    def cnpj_emissor_formatado(self) -> str:
        return format_cnpj(self.cnpj_emissor)

    def __str__(self):
        return f"NF {self.id} - {self.nome_emissor} ({self.cnpj_emissor_formatado})"