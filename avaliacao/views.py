from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import Avaliacao
from .forms import AvaliacaoForm
from artigos.models import Artigo

# REST Framework
from rest_framework import viewsets
from .serializers import AvaliacaoSerializer
from django.contrib.auth import get_user_model

User = get_user_model()

# 🌐 View para interface HTML (formulário manual)
@login_required
def avaliar_artigo(request, artigo_id):
    artigo = get_object_or_404(Artigo, id=artigo_id)
    avaliador = request.user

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
        return redirect('avaliacao:avaliar_artigo', artigo_id=artigo.id)

    return render(request, 'avaliacao/avaliar_artigo.html', {
        'form': form,
        'artigo': artigo
    })

# 🔁 ViewSet para API REST
class AvaliacaoViewSet(viewsets.ModelViewSet):
    queryset = Avaliacao.objects.all()
    serializer_class = AvaliacaoSerializer

    def perform_create(self, serializer):
        serializer.save(avaliador=self.request.user)
