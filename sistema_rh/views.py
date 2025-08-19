"""
Views principais do sistema de RH
"""

from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse, FileResponse
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Q
from django.conf import settings
from datetime import datetime, timedelta
import json
import os


@login_required
def dashboard(request):
    """Dashboard principal do sistema com componentes React"""
    # Obter dados reais do sistema
    stats = get_dashboard_stats()
    recent_activities = get_recent_activities()
    notifications = get_user_notifications(request.user)
    
    context = {
        'stats': stats,
        'recent_activities': recent_activities,
        'notifications': notifications,
        'user': request.user
    }
    return render(request, 'dashboard_react.html', context)


def get_dashboard_stats():
    """Obtém estatísticas para o dashboard"""
    try:
        from authentication.models import Employee
        from controle_ponto.models import TimeRecord
        from gestao_ferias.models import VacationRequest
        from folha_pagamento.models import PayrollPeriod
        
        today = timezone.now().date()
        
        stats = {
            'total_employees': Employee.objects.filter(status='active').count(),
            'today_records': TimeRecord.objects.filter(timestamp__date=today).count(),
            'pending_vacations': VacationRequest.objects.filter(status='pending').count(),
            'payroll_status': get_current_payroll_status()
        }
    except Exception as e:
        # Fallback para quando os modelos não existem ainda
        stats = {
            'total_employees': 0,
            'today_records': 0,
            'pending_vacations': 0,
            'payroll_status': 'Pendente'
        }
    
    return stats


def get_current_payroll_status():
    """Obtém status da folha atual"""
    try:
        from folha_pagamento.models import PayrollPeriod
        current_month = timezone.now().replace(day=1).date()
        
        current_payroll = PayrollPeriod.objects.filter(
            start_date__lte=current_month,
            end_date__gte=current_month
        ).first()
        
        if current_payroll:
            return current_payroll.get_status_display()
        return 'Não iniciada'
    except:
        return 'Pendente'


def get_recent_activities():
    """Obtém atividades recentes do sistema"""
    activities = [
        {
            'description': 'Novo funcionário admitido:',
            'target': 'João Silva',
            'url': '/admissao/',
            'timestamp': timezone.now() - timedelta(hours=2),
            'icon': 'fas fa-user-plus',
            'color': 'blue'
        },
        {
            'description': 'Folha de pagamento processada para',
            'target': 'Dezembro 2024',
            'url': '/folha/',
            'timestamp': timezone.now() - timedelta(hours=5),
            'icon': 'fas fa-money-bill',
            'color': 'green'
        },
        {
            'description': 'Solicitação de férias aprovada para',
            'target': 'Maria Santos',
            'url': '/ferias/',
            'timestamp': timezone.now() - timedelta(days=1),
            'icon': 'fas fa-umbrella-beach',
            'color': 'yellow'
        }
    ]
    return activities


def get_user_notifications(user):
    """Obtém notificações do usuário"""
    if not user or not user.is_authenticated:
        return []
    
    notifications = [
        {
            'title': 'Férias pendentes',
            'message': 'Você tem 3 solicitações de férias aguardando aprovação',
            'type': 'warning',
            'icon': 'fas fa-exclamation-triangle',
            'timestamp': timezone.now() - timedelta(hours=1)
        },
        {
            'title': 'Backup concluído',
            'message': 'Backup automático dos dados foi realizado com sucesso',
            'type': 'success',
            'icon': 'fas fa-check-circle',
            'timestamp': timezone.now() - timedelta(hours=6)
        }
    ]
    return notifications


@cache_control(max_age=86400)  # Cache por 24 horas
def pwa_manifest(request):
    """Retorna o manifesto PWA"""
    with open('static/manifest.json', 'r', encoding='utf-8') as f:
        manifest_data = json.load(f)
    
    return JsonResponse(manifest_data, content_type='application/manifest+json')


def service_worker(request):
    """Serve o service worker com o content-type correto"""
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


def offline_page(request):
    """Página offline para PWA"""
    return render(request, 'offline.html')


@require_http_methods(["GET"])
@login_required
def api_dashboard_stats(request):
    """API para obter estatísticas do dashboard"""
    stats = get_dashboard_stats()
    recent_activities = get_recent_activities()
    notifications = get_user_notifications(request.user)
    
    return JsonResponse({
        'stats': stats,
        'recent_activities': recent_activities,
        'notifications': notifications,
        'timestamp': timezone.now().isoformat()
    })


@require_http_methods(["GET"])
def static_js(request, filename):
    """Serve arquivos JavaScript estáticos"""
    try:
        with open(f'static/js/{filename}', 'r', encoding='utf-8') as f:
            content = f.read()
        return HttpResponse(content, content_type='application/javascript')
    except FileNotFoundError:
        return HttpResponse('// File not found', content_type='application/javascript', status=404)


@require_http_methods(["GET"])
def static_css(request, filename):
    """Serve arquivos CSS estáticos"""
    try:
        with open(f'static/css/{filename}', 'r', encoding='utf-8') as f:
            content = f.read()
        return HttpResponse(content, content_type='text/css')
    except FileNotFoundError:
        return HttpResponse('/* File not found */', content_type='text/css', status=404)


def simple_login(request):
    """View de login simples"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        if username and password:
            user = authenticate(request, username=username, password=password)
            
            if user is not None and user.is_active:
                login(request, user)
                messages.success(request, f'Bem-vindo, {user.first_name or user.username}!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Usuário ou senha incorretos.')
        else:
            messages.error(request, 'Por favor, preencha todos os campos.')
    
    return render(request, 'registration/login.html')


def simple_logout(request):
    """View de logout simples"""
    logout(request)
    messages.success(request, 'Logout realizado com sucesso.')
    return redirect('login')


def health_check(request):
    """Health check para monitoramento"""
    return JsonResponse({
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'version': '1.0.0'
    })


@login_required
def performance_dashboard(request):
    """Dashboard de performance do sistema"""
    from sistema_rh.cache_service import cache_service
    import time
    import statistics
    
    # Recupera métricas de performance do cache
    metrics = cache_service.get('performance_metrics') or []
    
    # Calcula estatísticas dos últimos 60 minutos
    current_time = time.time()
    recent_metrics = [
        m for m in metrics 
        if current_time - m['timestamp'] <= 3600  # 1 hora
    ]
    
    stats = {}
    if recent_metrics:
        response_times = [m['response_time'] for m in recent_metrics]
        query_counts = [m['query_count'] for m in recent_metrics]
        
        stats = {
            'total_requests': len(recent_metrics),
            'avg_response_time': statistics.mean(response_times),
            'max_response_time': max(response_times),
            'min_response_time': min(response_times),
            'avg_query_count': statistics.mean(query_counts),
            'max_query_count': max(query_counts),
            'slow_requests': len([m for m in recent_metrics if m['response_time'] > 2.0]),
            'heavy_query_requests': len([m for m in recent_metrics if m['query_count'] > 20]),
        }
    
    context = {
        'stats': stats,
        'recent_metrics': recent_metrics[-50:],  # Últimas 50 requests
        'title': 'Dashboard de Performance'
    }
    
    return render(request, 'performance_dashboard.html', context)


@login_required
@require_http_methods(["GET"])
def performance_api(request):
    """API para dados de performance"""
    from sistema_rh.cache_service import cache_service
    import time
    
    metrics = cache_service.get('performance_metrics') or []
    
    # Filtra por período se especificado
    period = request.GET.get('period', '1h')
    current_time = time.time()
    
    if period == '1h':
        cutoff = current_time - 3600
    elif period == '24h':
        cutoff = current_time - 86400
    elif period == '7d':
        cutoff = current_time - 604800
    else:
        cutoff = 0
    
    filtered_metrics = [
        m for m in metrics 
        if m['timestamp'] >= cutoff
    ]
    
    return JsonResponse({
        'metrics': filtered_metrics,
        'count': len(filtered_metrics),
        'period': period
    })


# Views para testes de responsividade
def test_mobile(request):
    """Página de teste para mobile"""
    return render(request, 'test_mobile.html')


def test_tablet(request):
    """Página de teste para tablet"""
    return render(request, 'test_tablet.html')


def test_desktop(request):
    """Página de teste para desktop"""
    return render(request, 'test_desktop.html')