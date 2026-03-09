# core/middleware/verificar_plano.py

from django.shortcuts import redirect
from django.utils.timezone import now
from core.models import PessoaJuridica, Assinatura

class VerificarPlanoMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            try:
                pj = PessoaJuridica.objects.get(responsavel=request.user)
                assinatura = Assinatura.objects.filter(
                    pessoa_juridica=pj, ativo=True
                ).order_by('-data_inicio').first()

                if not assinatura or (assinatura.data_fim and assinatura.data_fim < now().date()):
                    return redirect('plano_expirado')  # Você pode criar essa view/template
                request.plano = assinatura.plano  # anexa no request para usar nas views

            except PessoaJuridica.DoesNotExist:
                pass  # Não é responsável por uma PJ → acesso liberado ou controlado por outro middleware

        return self.get_response(request)