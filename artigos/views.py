from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import NoReverseMatch, reverse

from rest_framework import permissions, viewsets

from .forms import ArtigoForm
from .models import Artigo
from .serializers import ArtigoSerializer


def _redirect_home():
    """
    Redireciona para a home oficial que existir no projeto.
    Evita NoReverseMatch quando você muda 'portal' -> 'core' (ou vice-versa).
    """
    for name in ("core:home", "portal:home"):
        try:
            return redirect(reverse(name))
        except NoReverseMatch:
            continue
    return redirect("/")  # fallback final


@login_required
def submeter_artigo(request):
    """
    Submissão de artigo via formulário HTML.
    Restrito a usuários do tipo 'autor'.
    """
    if getattr(request.user, "tipo_usuario", None) != "autor":
        messages.error(request, "Acesso restrito: somente autores podem submeter artigos.")
        return _redirect_home()

    if request.method == "POST":
        form = ArtigoForm(request.POST, request.FILES)
        if form.is_valid():
            artigo = form.save(commit=False)
            artigo.autor = request.user
            artigo.save()
            messages.success(request, "Artigo submetido com sucesso.")
            return redirect("artigos:meus_artigos")
        messages.error(request, "Corrija os erros no formulário.")
    else:
        form = ArtigoForm()

    return render(request, "artigos/submeter_artigo.html", {"form": form})


@login_required
def meus_artigos(request):
    """
    Lista os artigos do autor logado.
    """
    if getattr(request.user, "tipo_usuario", None) != "autor" and not request.user.is_staff:
        messages.error(request, "Acesso restrito.")
        return _redirect_home()

    qs = (
        Artigo.objects.filter(autor=request.user)
        .select_related("autor")
        .order_by("-id")
    )
    return render(request, "artigos/meus_artigos.html", {"artigos": qs})


class ArtigoViewSet(viewsets.ModelViewSet):
    """
    API REST para Artigos.
    - Usuário autenticado vê apenas seus próprios artigos (por padrão).
    - Staff pode ver tudo.
    """
    serializer_class = ArtigoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Artigo.objects.all().select_related("autor").order_by("-id")
        if user.is_staff or user.is_superuser:
            return qs
        return qs.filter(autor=user)

    def perform_create(self, serializer):
        serializer.save(autor=self.request.user)