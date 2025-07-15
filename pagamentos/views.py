# views.py
from django.shortcuts import render, redirect
from .forms import PagamentoForm

def submeter_pagamento(request):
    if request.method == 'POST':
        form = PagamentoForm(request.POST, request.FILES)
        if form.is_valid():
            pagamento = form.save(commit=False)
            pagamento.usuario = request.user
            pagamento.status = 'pendente'
            pagamento.save()
            return redirect('meus_pagamentos')  # Redirecione conforme sua estrutura
    else:
        form = PagamentoForm()
    return render(request, 'pagamentos/submeter_pagamento.html', {'form': form})