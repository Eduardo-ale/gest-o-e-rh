"""
Views simples para inicialização rápida do sistema
"""

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods


def simple_login(request):
    """View de login simples"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        print(f"DEBUG: Tentativa de login - Username: '{username}', Password length: {len(password)}")
        
        if username and password:
            user = authenticate(request, username=username, password=password)
            print(f"DEBUG: Resultado da autenticação: {user}")
            
            if user is not None and user.is_active:
                login(request, user)
                print(f"DEBUG: Login realizado com sucesso para: {user.username}")
                messages.success(request, f'Bem-vindo, {user.first_name or user.username}!')
                return redirect('dashboard')
            else:
                print(f"DEBUG: Falha na autenticação para username: '{username}'")
                messages.error(request, 'Usuário ou senha incorretos.')
        else:
            messages.error(request, 'Por favor, preencha todos os campos.')
    
    # Usar template de teste temporariamente
    if request.GET.get('test'):
        return render(request, 'login_test.html')
    
    return render(request, 'login_test.html')


def simple_logout(request):
    """View de logout simples"""
    logout(request)
    messages.success(request, 'Logout realizado com sucesso.')
    return redirect('login')


@login_required
def simple_dashboard(request):
    """Dashboard moderno com componentes React"""
    # Tentar obter dados reais dos módulos
    try:
        from authentication.models import Employee
        total_employees = Employee.objects.filter(status='ativo').count()
    except:
        total_employees = 5  # Valor padrão
    
    try:
        from controle_ponto.models import TimeRecord
        from datetime import date
        today_records = TimeRecord.objects.filter(date=date.today()).count()
    except:
        today_records = 12  # Valor padrão
    
    try:
        from gestao_ferias.models import VacationRequest
        pending_vacations = VacationRequest.objects.filter(status='pendente').count()
    except:
        pending_vacations = 3  # Valor padrão
    
    context = {
        'user': request.user,
        'stats': {
            'total_employees': total_employees,
            'today_records': today_records,
            'pending_vacations': pending_vacations,
            'payroll_status': 'OK'
        },
        'recent_activities': [
            {
                'description': 'Sistema iniciado com sucesso',
                'target': 'Sistema de RH',
                'timestamp': 'Agora',
                'icon': 'fas fa-check-circle',
                'color': 'success'
            }
        ],
        'notifications': [
            {
                'title': 'Bem-vindo!',
                'message': 'Sistema de Gestão de RH iniciado com sucesso.',
                'type': 'success',
                'icon': 'fas fa-check-circle',
                'timestamp': 'Agora'
            }
        ]
    }
    
    # Forçar uso do template React
    return render(request, 'dashboard_react.html', context)


def health_check(request):
    """Health check simples"""
    return HttpResponse('OK', content_type='text/plain')


def offline_page(request):
    """Página offline para PWA"""
    return render(request, 'offline.html')


def service_worker(request):
    """Serve o service worker com o content-type correto"""
    from django.http import FileResponse
    from django.conf import settings
    import os
    
    sw_path = os.path.join(settings.STATICFILES_DIRS[0], 'sw.js')
    
    try:
        response = FileResponse(
            open(sw_path, 'rb'),
            content_type='application/javascript'
        )
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        return response
    except FileNotFoundError:
        return HttpResponse('Service Worker not found', status=404)


@require_http_methods(["GET"])
@login_required
def api_dashboard_stats(request):
    """API para obter estatísticas do dashboard para componentes React"""
    # Obter dados atualizados
    try:
        from authentication.models import Employee
        total_employees = Employee.objects.filter(status='ativo').count()
    except:
        total_employees = 5
    
    try:
        from controle_ponto.models import TimeRecord
        from datetime import date
        today_records = TimeRecord.objects.filter(date=date.today()).count()
    except:
        today_records = 12
    
    try:
        from gestao_ferias.models import VacationRequest
        pending_vacations = VacationRequest.objects.filter(status='pendente').count()
    except:
        pending_vacations = 3
    
    return JsonResponse({
        'stats': {
            'total_employees': total_employees,
            'today_records': today_records,
            'pending_vacations': pending_vacations,
            'payroll_status': 'OK'
        },
        'timestamp': 'now'
    })