from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import render, get_object_or_404

from .models import Certificado


def home(request):
    return render(request, 'certificados/index.html')


@login_required
def meus_certificados(request):
    certificados = Certificado.objects.filter(
        usuario=request.user
    ).order_by("-data_emissao")
    return render(request, "certificados/lista.html", {"certificados": certificados})


def validar_certificado(request, codigo):
    try:
        import uuid
        codigo_uuid = uuid.UUID(str(codigo))
        certificado = Certificado.objects.select_related("usuario", "artigo").get(
            codigo_validacao=codigo_uuid
        )
        return render(request, "certificados/valido.html", {"certificado": certificado})
    except (Certificado.DoesNotExist, ValueError):
        return render(request, "certificados/invalido.html", status=404)


@login_required
def download_certificado(request, cert_id):
    certificado = get_object_or_404(
        Certificado,
        id=cert_id,
        usuario=request.user
    )
    if not certificado.arquivo_pdf:
        raise Http404("PDF não disponível para este certificado.")

    response = FileResponse(
        certificado.arquivo_pdf.open("rb"),
        content_type="application/pdf"
    )
    response["Content-Disposition"] = f'attachment; filename="certificado_{certificado.codigo_validacao}.pdf"'
    return response
