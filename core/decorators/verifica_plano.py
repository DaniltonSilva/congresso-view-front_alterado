# core/decorators/verifica_plano.py

from functools import wraps
from django.shortcuts import redirect
from django.utils.timezone import now
from core.models import PessoaJuridica, Assinatura

def verifica_plano(campo_requisito):
    """
    Decorator para validar se o plano ativo do usuário tem acesso ao recurso (campo_requisito)
    Ex: @verifica_plano('inclui_pagamentos')
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')  # ou raise PermissionDenied()

            try:
                pj = PessoaJuridica.objects.get(responsavel=request.user)
                assinatura = Assinatura.objects.filter(
                    pessoa_juridica=pj, ativo=True
                ).order_by('-data_inicio').first()

                if not assinatura or (assinatura.data_fim and assinatura.data_fim < now().date()):
                    return redirect('plano_expirado')  # criar esta view

                plano = assinatura.plano

                if not getattr(plano, campo_requisito, False):
                    return redirect('acesso_negado')  # criar esta view também

            except PessoaJuridica.DoesNotExist:
                return redirect('sem_acesso')  # caso o usuário não seja gestor de uma PJ

            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator