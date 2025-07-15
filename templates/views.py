from django.shortcuts import render

def home(request):
    return render(request, 'certificados/home.html')
