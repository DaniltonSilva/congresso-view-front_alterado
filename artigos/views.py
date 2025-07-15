from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .forms import ArtigoForm
from .models import Artigo

# 🔁 Django REST Framework
from rest_framework import viewsets, permissions
from .serializers import ArtigoSerializer

# 🌐 View tradicional para submissão via HTML
@login_required
def submeter_artigo(request):
    if request.user.tipo_usuario != 'autor':
        return redirect('home')  # ou página de acesso negado

    if request.method == 'POST':
        form = ArtigoForm(request.POST, request.FILES)
        if form.is_valid():
            artigo = form.save(commit=False)
            artigo.autor = request.user
            artigo.save()
            return redirect('meus_artigos')  # ajuste conforme sua URL nomeada
    else:
        form = ArtigoForm()

    return render(request, 'artigos/submeter_artigo.html', {'form': form})

# 🔁 ViewSet para API REST
class ArtigoViewSet(viewsets.ModelViewSet):
    queryset = Artigo.objects.all()
    serializer_class = ArtigoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(autor=self.request.user)