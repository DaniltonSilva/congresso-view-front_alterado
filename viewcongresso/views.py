
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.contrib import messages
import json

@csrf_exempt
@require_http_methods(["POST"])
def login_view(request):
    """API endpoint para login"""
    try:
        data = json.loads(request.body)
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return JsonResponse({'error': 'Email e senha são obrigatórios'}, status=400)
        
        # Tenta autenticar com email como username
        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            login(request, user)
            return JsonResponse({
                'success': True,
                'user': {
                    'id': str(user.id),
                    'name': user.get_full_name() or user.username,
                    'email': user.email,
                    'role': 'student',
                    'isActive': user.is_active
                }
            })
        else:
            return JsonResponse({'error': 'Credenciais inválidas'}, status=401)
            
    except json.JSONDecodeError:
        return JsonResponse({'error': 'JSON inválido'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def logout_view(request):
    """API endpoint para logout"""
    logout(request)
    return JsonResponse({'success': True})

@csrf_exempt
@require_http_methods(["POST"])
def register_view(request):
    """API endpoint para registro"""
    try:
        data = json.loads(request.body)
        email = data.get('email')
        password = data.get('password')
        name = data.get('name', '')
        
        if not email or not password:
            return JsonResponse({'error': 'Email e senha são obrigatórios'}, status=400)
        
        # Verifica se o usuário já existe
        if User.objects.filter(email=email).exists():
            return JsonResponse({'error': 'Usuário já existe'}, status=400)
        
        # Cria o usuário
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=name
        )
        
        return JsonResponse({
            'success': True,
            'user': {
                'id': str(user.id),
                'name': user.get_full_name() or user.username,
                'email': user.email,
                'role': 'student',
                'isActive': user.is_active
            }
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'JSON inválido'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def current_user_view(request):
    """Retorna dados do usuário atual"""
    user = request.user
    return JsonResponse({
        'id': str(user.id),
        'name': user.get_full_name() or user.username,
        'email': user.email,
        'role': 'student',
        'isActive': user.is_active
    })

@login_required
@csrf_exempt
def user_profile_view(request):
    """Gerencia perfil do usuário"""
    user = request.user
    if request.method == 'GET':
        return JsonResponse({
            'id': str(user.id),
            'name': user.get_full_name() or user.username,
            'email': user.email,
            'phone': '',
            'institution': '',
            'bio': '',
            'role': 'student',
            'is_active': user.is_active,
            'created_at': user.date_joined.isoformat()
        })
    
    elif request.method == 'PUT':
        try:
            data = json.loads(request.body)
            user.first_name = data.get('name', user.first_name)
            user.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Perfil atualizado com sucesso'
            })
        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON inválido'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

@login_required
def evaluators_view(request):
    """Lista de avaliadores (dados mock)"""
    evaluators = [
        {
            'id': '1',
            'name': 'Dr. João Silva',
            'email': 'joao.silva@universidade.edu.br',
            'institution': 'Universidade Federal',
            'research_areas': ['Administração', 'Marketing'],
            'evaluation_areas': ['Administração', 'Marketing'],
            'role': 'evaluator',
            'is_active': True
        },
        {
            'id': '2',
            'name': 'Dra. Maria Santos',
            'email': 'maria.santos@instituto.edu.br',
            'institution': 'Instituto Tecnológico',
            'research_areas': ['Finanças', 'Contabilidade'],
            'evaluation_areas': ['Finanças', 'Contabilidade'],
            'role': 'evaluator',
            'is_active': True
        }
    ]
    
    return JsonResponse(evaluators, safe=False)

@login_required
@csrf_exempt
def articles_view(request):
    """Gerencia artigos"""
    articles = [
        {
            'id': '1',
            'title': 'Artigo de Exemplo',
            'author': request.user.get_full_name() or request.user.username,
            'status': 'draft',
            'created_at': '2024-01-01T00:00:00Z'
        }
    ]
    
    if request.method == 'GET':
        return JsonResponse(articles, safe=False)
    elif request.method == 'POST':
        return JsonResponse({'success': True, 'message': 'Artigo criado'})

@login_required
@csrf_exempt
def events_view(request):
    """Gerencia eventos"""
    events = [
        {
            'id': '1',
            'title': 'Congresso de Exemplo',
            'description': 'Descrição do evento',
            'start_date': '2024-06-01',
            'end_date': '2024-06-03',
            'status': 'active'
        }
    ]
    
    if request.method == 'GET':
        return JsonResponse(events, safe=False)
    elif request.method == 'POST':
        return JsonResponse({'success': True, 'message': 'Evento criado'})

# Views tradicionais do Django (não API)
def cadastro_geral(request):
    """Página de cadastro tradicional do Django"""
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        name = request.POST.get('name', '')
        
        if email and password:
            if not User.objects.filter(email=email).exists():
                user = User.objects.create_user(
                    username=email,
                    email=email,
                    password=password,
                    first_name=name
                )
                login(request, user)
                messages.success(request, 'Cadastro realizado com sucesso!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Usuário já existe!')
        else:
            messages.error(request, 'Email e senha são obrigatórios!')
    
    return render(request, 'registration/cadastro_geral.html')

@login_required
def dashboard(request):
    """Dashboard do usuário"""
    return render(request, 'dashboard.html', {
        'user': request.user,
        'artigos': []  # Lista vazia por enquanto
    })
