# usuarios/models.py
from __future__ import annotations

import re
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _


def only_digits(v: str) -> str:
    return re.sub(r"\D", "", v or "")


def validate_cpf(value: str) -> None:
    cpf = only_digits(value)
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        raise ValidationError(_("CPF inválido."))

    def calc_digit(base: str, weights: list[int]) -> str:
        total = sum(int(d) * w for d, w in zip(base, weights))
        mod = total % 11
        return "0" if mod < 2 else str(11 - mod)

    d1 = calc_digit(cpf[:9], list(range(10, 1, -1)))
    d2 = calc_digit(cpf[:9] + d1, list(range(11, 1, -1)))
    if cpf[-2:] != d1 + d2:
        raise ValidationError(_("CPF inválido."))


def validate_cnpj(value: str) -> None:
    cnpj = only_digits(value)
    if len(cnpj) != 14 or cnpj == cnpj[0] * 14:
        raise ValidationError(_("CNPJ inválido."))

    def calc_digit(base: str, weights: list[int]) -> str:
        total = sum(int(d) * w for d, w in zip(base, weights))
        mod = total % 11
        return "0" if mod < 2 else str(11 - mod)

    w1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    w2 = [6] + w1

    d1 = calc_digit(cnpj[:12], w1)
    d2 = calc_digit(cnpj[:12] + d1, w2)
    if cnpj[-2:] != d1 + d2:
        raise ValidationError(_("CNPJ inválido."))


def validate_cpf_or_cnpj(value: str) -> None:
    digits = only_digits(value)
    if len(digits) == 11:
        validate_cpf(digits)
    elif len(digits) == 14:
        validate_cnpj(digits)
    else:
        raise ValidationError(_("Informe um CPF (11 dígitos) ou CNPJ (14 dígitos)."))


class TipoUsuario(models.TextChoices):
    AUTOR = "autor", _("Autor")
    AVALIADOR = "avaliador", _("Avaliador")
    ORGANIZADOR = "organizador", _("Organizador")
    ADMIN = "admin", _("Admin")


class Usuario(AbstractUser):
    """
    User customizado (mínimo para destravar).
    Mantém compatível com Admin/DRF/Social Auth.
    """
    email = models.EmailField(_("e-mail"), unique=True)
    tipo_usuario = models.CharField(
        max_length=20, choices=TipoUsuario.choices, default=TipoUsuario.AUTOR
    )

    # opcional: deixar username opcional, mas não é obrigatório agora
    # USERNAME_FIELD = "email"
    # REQUIRED_FIELDS = ["username"]

    def __str__(self) -> str:
        return self.get_full_name() or self.email or self.username


class Formacao(models.TextChoices):
    ENSINO_MEDIO = "ensino_medio", _("Ensino médio")
    GRADUACAO = "graduacao", _("Graduação")
    POS_GRADUACAO = "pos_graduacao", _("Pós-graduação")
    MESTRADO = "mestrado", _("Mestrado")
    DOUTORADO = "doutorado", _("Doutorado")


class Perfil(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil")

    documento = models.CharField(
        _("CPF/CNPJ"),
        max_length=18,
        unique=True,
        validators=[validate_cpf_or_cnpj],
        help_text=_("Informe CPF ou CNPJ (apenas números ou com máscara)."),
    )
    data_nascimento = models.DateField(_("Data de nascimento"), null=True, blank=True)
    formacao = models.CharField(_("Formação"), max_length=20, choices=Formacao.choices, blank=True, default="")

    cep = models.CharField(_("CEP"), max_length=9, blank=True, default="")
    logradouro = models.CharField(_("Logradouro"), max_length=120, blank=True, default="")
    numero = models.CharField(_("Número"), max_length=20, blank=True, default="")
    complemento = models.CharField(_("Complemento"), max_length=60, blank=True, default="")
    bairro = models.CharField(_("Bairro"), max_length=80, blank=True, default="")
    cidade = models.CharField(_("Cidade"), max_length=80, blank=True, default="")
    estado = models.CharField(_("UF"), max_length=2, blank=True, default="")

    criado_em = models.DateTimeField(auto_now_add=True)

    def clean(self):
        self.documento = only_digits(self.documento)

    def __str__(self) -> str:
        return f"Perfil({self.user_id})"