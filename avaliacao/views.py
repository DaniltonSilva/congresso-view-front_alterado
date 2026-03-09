from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages as django_messages
from .models import Avaliacao
from .forms import AvaliacaoForm
from artigos.models import Artigo

from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from .serializers import AvaliacaoSerializer
from django.contrib.auth import get_user_model

User = get_user_model()


@login_required
def avaliar_artigo(request, artigo_id):
    artigo = get_object_or_404(Artigo, id=artigo_id)
    avaliador = request.user

    if artigo.autor == avaliador:
        django_messages.error(request, "Você não pode avaliar seu próprio artigo.")
        return redirect("avaliacao:lista")

    avaliacao_existente = Avaliacao.objects.filter(artigo=artigo, avaliador=avaliador).first()

    if avaliacao_existente:
        form = AvaliacaoForm(request.POST or None, instance=avaliacao_existente)
    else:
        form = AvaliacaoForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        avaliacao = form.save(commit=False)
        avaliacao.artigo = artigo
        avaliacao.avaliador = avaliador
        avaliacao.save()

        if artigo.status == "pendente":
            artigo.status = "em_avaliacao"
            artigo.save(update_fields=["status"])

        django_messages.success(request, "Avaliação salva com sucesso!")
        return redirect('avaliacao:avaliar_artigo', artigo_id=artigo.id)

    return render(request, 'avaliacao/avaliar_artigo.html', {
        'form': form,
        'artigo': artigo
    })


@login_required
def lista_avaliacoes(request):
    avaliacoes = Avaliacao.objects.filter(
        avaliador=request.user
    ).select_related("artigo").order_by("-data_avaliacao")
    return render(request, "avaliacao/lista.html", {"avaliacoes": avaliacoes})


class AvaliacaoViewSet(viewsets.ModelViewSet):
    serializer_class = AvaliacaoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, "is_staff", False):
            return Avaliacao.objects.all().select_related("artigo", "avaliador")
        return Avaliacao.objects.filter(avaliador=user).select_related("artigo")

    def perform_create(self, serializer):
        artigo = serializer.validated_data.get("artigo")
        if artigo and artigo.autor == self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Você não pode avaliar seu próprio artigo.")
        serializer.save(avaliador=self.request.user)

    def perform_update(self, serializer):
        if serializer.instance.avaliador != self.request.user and not self.request.user.is_staff:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Você só pode editar suas próprias avaliações.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.avaliador != self.request.user and not self.request.user.is_staff:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Você só pode excluir suas próprias avaliações.")
        instance.delete()
