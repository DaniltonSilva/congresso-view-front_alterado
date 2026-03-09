from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("meus/", views.meus_certificados, name="meus_certificados"),
    path("validar/<uuid:codigo>/", views.validar_certificado, name="validar"),
    path("download/<int:cert_id>/", views.download_certificado, name="download"),
]
