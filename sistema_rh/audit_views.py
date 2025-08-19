"""
Views para o dashboard de auditoria e monitoramento de segurança.
"""
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import JsonResponse
from django.db.models import Count, Q
from django.utils import timezone
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from .models import AuditLog, SecurityAlert
from .logging_config import audit_logger
import json


def is_admin_or_hr(user):
    """Verifica se o usuário é admin ou RH."""
    return user.is_superuser or user.groups.filter(name__in=['RH', 'Administradores']).exists()


@login_required
@user_passes_test(is_admin_or_hr)
def audit_dashboard(request):
    """Dashboard principal de auditoria."""
    
    # Período padrão: últimos 30 dias
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)
    
    # Filtros da requisição
    if request.GET.get('start_date'):
        start_date = datetime.strptime(request.GET.get('start_date'), '%Y-%m-%d')
    if request.GET.get('end_date'):
        end_date = datetime.strptime(request.GET.get('end_date'), '%Y-%m-%d')
    
    # Estatísticas gerais
    total_actions = AuditLog.objects.filter(
        timestamp__range=[start_date, end_date]
    ).count()
    
    failed_actions = AuditLog.objects.filter(
        timestamp__range=[start_date, end_date],
        success=False
    ).count()
    
    unique_users = AuditLog.objects.filter(
        timestamp__range=[start_date, end_date],
        user__isnull=False
    ).values('user').distinct().count()
    
    open_alerts = SecurityAlert.objects.filter(status='OPEN').count()
    
    # Ações por tipo
    actions_by_type = AuditLog.objects.filter(
        timestamp__range=[start_date, end_date]
    ).values('action').annotate(count=Count('id')).order_by('-count')
    
    # Recursos mais acessados
    resources_by_access = AuditLog.objects.filter(
        timestamp__range=[start_date, end_date]
    ).values('resource').annotate(count=Count('id')).order_by('-count')
    
    # Usuários mais ativos
    top_users = AuditLog.objects.filter(
        timestamp__range=[start_date, end_date],
        user__isnull=False
    ).values('user__username', 'user__first_name', 'user__last_name').annotate(
        count=Count('id')
    ).order_by('-count')[:10]
    
    # IPs mais ativos
    top_ips = AuditLog.objects.filter(
        timestamp__range=[start_date, end_date],
        ip_address__isnull=False
    ).values('ip_address').annotate(count=Count('id')).order_by('-count')[:10]
    
    # Atividade por hora (últimas 24h)
    last_24h = timezone.now() - timedelta(hours=24)
    hourly_activity = []
    for i in range(24):
        hour_start = last_24h + timedelta(hours=i)
        hour_end = hour_start + timedelta(hours=1)
        count = AuditLog.objects.filter(
            timestamp__range=[hour_start, hour_end]
        ).count()
        hourly_activity.append({
            'hour': hour_start.strftime('%H:00'),
            'count': count
        })
    
    # Alertas recentes
    recent_alerts = SecurityAlert.objects.filter(
        status='OPEN'
    ).order_by('-created_at')[:5]
    
    context = {
        'total_actions': total_actions,
        'failed_actions': failed_actions,
        'unique_users': unique_users,
        'open_alerts': open_alerts,
        'success_rate': round((total_actions - failed_actions) / total_actions * 100, 1) if total_actions > 0 else 0,
        'actions_by_type': actions_by_type,
        'resources_by_access': resources_by_access,
        'top_users': top_users,
        'top_ips': top_ips,
        'hourly_activity': hourly_activity,
        'recent_alerts': recent_alerts,
        'start_date': start_date.strftime('%Y-%m-%d'),
        'end_date': end_date.strftime('%Y-%m-%d'),
    }
    
    return render(request, 'sistema_rh/audit_dashboard.html', context)


@login_required
@user_passes_test(is_admin_or_hr)
def audit_logs(request):
    """Lista detalhada de logs de auditoria."""
    
    logs = AuditLog.objects.select_related('user').all()
    
    # Filtros
    if request.GET.get('user'):
        logs = logs.filter(user__username__icontains=request.GET.get('user'))
    
    if request.GET.get('action'):
        logs = logs.filter(action=request.GET.get('action'))
    
    if request.GET.get('resource'):
        logs = logs.filter(resource=request.GET.get('resource'))
    
    if request.GET.get('success') is not None:
        success = request.GET.get('success').lower() == 'true'
        logs = logs.filter(success=success)
    
    if request.GET.get('ip_address'):
        logs = logs.filter(ip_address=request.GET.get('ip_address'))
    
    if request.GET.get('start_date'):
        start_date = datetime.strptime(request.GET.get('start_date'), '%Y-%m-%d')
        logs = logs.filter(timestamp__gte=start_date)
    
    if request.GET.get('end_date'):
        end_date = datetime.strptime(request.GET.get('end_date'), '%Y-%m-%d')
        logs = logs.filter(timestamp__lte=end_date)
    
    # Paginação
    paginator = Paginator(logs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Registra acesso ao log de auditoria
    audit_logger.log_user_action(
        user=request.user,
        action='VIEW',
        resource='AUDIT_LOG',
        details={'filters': dict(request.GET)},
        ip_address=request.META.get('REMOTE_ADDR'),
        user_agent=request.META.get('HTTP_USER_AGENT')
    )
    
    context = {
        'page_obj': page_obj,
        'filters': request.GET,
        'action_choices': AuditLog.ACTION_CHOICES,
        'resource_choices': AuditLog.RESOURCE_CHOICES,
    }
    
    return render(request, 'sistema_rh/audit_logs.html', context)


@login_required
@user_passes_test(is_admin_or_hr)
def security_alerts(request):
    """Lista de alertas de segurança."""
    
    alerts = SecurityAlert.objects.select_related('user', 'resolved_by').all()
    
    # Filtros
    if request.GET.get('severity'):
        alerts = alerts.filter(severity=request.GET.get('severity'))
    
    if request.GET.get('status'):
        alerts = alerts.filter(status=request.GET.get('status'))
    
    if request.GET.get('alert_type'):
        alerts = alerts.filter(alert_type__icontains=request.GET.get('alert_type'))
    
    # Paginação
    paginator = Paginator(alerts, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'filters': request.GET,
        'severity_choices': SecurityAlert.SEVERITY_CHOICES,
        'status_choices': SecurityAlert.STATUS_CHOICES,
    }
    
    return render(request, 'sistema_rh/security_alerts.html', context)


@login_required
@user_passes_test(is_admin_or_hr)
def resolve_alert(request, alert_id):
    """Resolve um alerta de segurança."""
    
    if request.method == 'POST':
        alert = get_object_or_404(SecurityAlert, id=alert_id)
        
        status = request.POST.get('status')
        if status in ['RESOLVED', 'FALSE_POSITIVE']:
            alert.status = status
            alert.resolved_at = timezone.now()
            alert.resolved_by = request.user
            alert.save()
            
            # Registra a resolução
            audit_logger.log_user_action(
                user=request.user,
                action='UPDATE',
                resource='SECURITY_ALERT',
                details={
                    'alert_id': alert_id,
                    'new_status': status,
                    'alert_type': alert.alert_type
                },
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT')
            )
            
            return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


@login_required
@user_passes_test(is_admin_or_hr)
def audit_api_stats(request):
    """API para estatísticas do dashboard (AJAX)."""
    
    # Período
    days = int(request.GET.get('days', 7))
    end_date = timezone.now()
    start_date = end_date - timedelta(days=days)
    
    # Atividade diária
    daily_activity = []
    for i in range(days):
        day = start_date + timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        
        total = AuditLog.objects.filter(
            timestamp__range=[day_start, day_end]
        ).count()
        
        failed = AuditLog.objects.filter(
            timestamp__range=[day_start, day_end],
            success=False
        ).count()
        
        daily_activity.append({
            'date': day.strftime('%Y-%m-%d'),
            'total': total,
            'failed': failed,
            'success': total - failed
        })
    
    # Falhas por tipo
    failure_types = AuditLog.objects.filter(
        timestamp__range=[start_date, end_date],
        success=False
    ).values('action').annotate(count=Count('id')).order_by('-count')
    
    return JsonResponse({
        'daily_activity': daily_activity,
        'failure_types': list(failure_types)
    })


@login_required
@user_passes_test(is_admin_or_hr)
def user_activity_detail(request, user_id):
    """Detalhes da atividade de um usuário específico."""
    
    from django.contrib.auth.models import User
    user = get_object_or_404(User, id=user_id)
    
    # Últimas 30 dias
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)
    
    logs = AuditLog.objects.filter(
        user=user,
        timestamp__range=[start_date, end_date]
    ).order_by('-timestamp')
    
    # Estatísticas do usuário
    total_actions = logs.count()
    failed_actions = logs.filter(success=False).count()
    
    actions_by_type = logs.values('action').annotate(
        count=Count('id')
    ).order_by('-count')
    
    resources_accessed = logs.values('resource').annotate(
        count=Count('id')
    ).order_by('-count')
    
    # IPs utilizados
    ips_used = logs.values('ip_address').annotate(
        count=Count('id')
    ).order_by('-count')
    
    # Paginação dos logs
    paginator = Paginator(logs, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'target_user': user,
        'total_actions': total_actions,
        'failed_actions': failed_actions,
        'success_rate': round((total_actions - failed_actions) / total_actions * 100, 1) if total_actions > 0 else 0,
        'actions_by_type': actions_by_type,
        'resources_accessed': resources_accessed,
        'ips_used': ips_used,
        'page_obj': page_obj,
    }
    
    return render(request, 'sistema_rh/user_activity_detail.html', context)