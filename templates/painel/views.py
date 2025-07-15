from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render

@staff_member_required
def relatorios(request):
    return render(request, 'painel/relatorios.html')

@staff_member_required
def admin_dashboard(request):
    return render(request, 'painel/admin_dashboard.html')
