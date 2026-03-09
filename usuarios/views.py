# usuarios/views.py
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import login
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods

from core.models import PessoaFisica, PessoaJuridica
from rest_framework import permissions, viewsets

from .forms import CadastroGeralForm
from .models import Usuario
from .serializers import UsuarioSerializer


def _safe_next_url(request, default: str = "") -> str:
    """
    Evita open redirect (ex.: next=https://site-malicioso.com).
    Só aceita URLs locais ou no mesmo host.
    """
    next_url = (request.GET.get("next") or request.POST.get("next") or "").strip()
    if not next_url:
        return default
    if url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return default


@require_http_methods(["GET", "POST"])
def cadastro_geral(request):
    """
    Cadastro unificado PF/PJ (estilo plataforma grande):
    - operação atômica (User + PF/PJ)
    - normalização de e-mail/username
    - next seguro
    """
    next_url = _safe_next_url(request, default="")

    if request.method == "POST":
        form = CadastroGeralForm(request.POST)

        if form.is_valid():
            email = (form.cleaned_data.get("email") or "").strip().lower()
            username = (form.cleaned_data.get("username") or "").strip()

            # Checagens defensivas (mesmo que o model tenha unique=True)
            if email and Usuario.objects.filter(email__iexact=email).exists():
                form.add_error("email", "Este e-mail já está em uso.")
            if username and Usuario.objects.filter(username__iexact=username).exists():
                form.add_error("username", "Este usuário (username) já está em uso.")

        if form.is_valid():
            tipo = form.cleaned_data["tipo"]

            try:
                with transaction.atomic():
                    usuario = form.save(commit=False)

                    # Padronizações
                    usuario.email = (form.cleaned_data.get("email") or "").strip().lower()
                    usuario.username = (form.cleaned_data.get("username") or "").strip()

                    # Seu form usa "nome" (string única)
                    usuario.first_name = (form.cleaned_data.get("nome") or "").strip()

                    usuario.save()

                    if tipo == "pf":
                        PessoaFisica.objects.create(
                            user=usuario,
                            cpf=form.cleaned_data.get("cpf", ""),
                            telefone=form.cleaned_data.get("telefone", ""),

                            # Se você ainda tem um campo texto antigo:
                            endereco=form.cleaned_data.get("endereco", ""),

                            # Novos campos (precisam existir no model)
                            data_nascimento=form.cleaned_data.get("data_nascimento"),
                            formacao=form.cleaned_data.get("formacao", ""),

                            cep=form.cleaned_data.get("cep", ""),
                            logradouro=form.cleaned_data.get("logradouro", ""),
                            numero=form.cleaned_data.get("numero", ""),
                            complemento=form.cleaned_data.get("complemento", ""),
                            bairro=form.cleaned_data.get("bairro", ""),
                            cidade=form.cleaned_data.get("cidade", ""),
                            estado=(form.cleaned_data.get("estado", "") or "").upper(),
                        )

                    elif tipo == "pj":
                        PessoaJuridica.objects.create(
                            responsavel=usuario,
                            nome_fantasia=form.cleaned_data.get("nome_fantasia", ""),
                            razao_social=form.cleaned_data.get("razao_social", ""),
                            cnpj=form.cleaned_data.get("cnpj", ""),

                            telefone=form.cleaned_data.get("telefone_pj", ""),
                            email=(form.cleaned_data.get("email_pj") or "").strip().lower(),

                            # Campo antigo texto
                            endereco=form.cleaned_data.get("endereco_pj", ""),

                            # Novos campos (precisam existir no model)
                            cep=form.cleaned_data.get("cep_pj", ""),
                            logradouro=form.cleaned_data.get("logradouro_pj", ""),
                            numero=form.cleaned_data.get("numero_pj", ""),
                            complemento=form.cleaned_data.get("complemento_pj", ""),
                            bairro=form.cleaned_data.get("bairro_pj", ""),
                            cidade=form.cleaned_data.get("cidade_pj", ""),
                            estado=(form.cleaned_data.get("estado_pj", "") or "").upper(),
                        )
                    else:
                        # defesa: tipo inválido
                        raise ValueError("Tipo de cadastro inválido.")

                # Login só depois de tudo criado
                login(request, usuario)
                messages.success(request, "Cadastro realizado com sucesso!")

                # prioriza next seguro; senão vai para escolha de plano
                if next_url:
                    return redirect(next_url)
                return redirect("escolher_plano")

            except Exception:
                # não expõe detalhe em prod
                messages.error(
                    request,
                    "Não foi possível concluir o cadastro. Tente novamente e revise os campos.",
                )
        else:
            messages.error(request, "Há erros no formulário. Verifique os campos destacados.")

    else:
        form = CadastroGeralForm()

    return render(
        request,
        "usuarios/cadastro_geral.html",
        {"form": form, "next": next_url},
    )


# -----------------------------------------------------------------------------
# 🔁 API REST ViewSet (mais “plataforma”)
# -----------------------------------------------------------------------------
class UsuarioViewSet(viewsets.ModelViewSet):
    """
    API de usuários.
    - Em produção, geralmente só admin pode listar/editar usuários.
    - Se você quer permitir que o usuário veja/edite seu próprio perfil,
      o ideal é criar um endpoint separado (ex.: /api/me/).
    """
    queryset = Usuario.objects.all().order_by("-id")
    serializer_class = UsuarioSerializer
    permission_classes = [permissions.IsAdminUser]  # mais seguro por padrão

    # Se tiver relacionamentos pesados, você pode otimizar aqui:
    # def get_queryset(self):
    #     return super().get_queryset().select_related(...)