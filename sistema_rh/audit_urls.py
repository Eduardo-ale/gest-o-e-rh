"""
URLs para o sistema de auditoria.
"""
from django.urls import path
from . import audit_views

app_name = 'audit'

urlpatterns = [
    # Dashboard principal
    path('', audit_views.audit_dashboard, name='dashboard'),
    
    # Logs de auditoria
    path('logs/', audit_views.audit_logs, name='logs'),
    
    # Alertas de segurança
    path('alerts/', audit_views.security_alerts, name='alerts'),
    path('alerts/<int:alert_id>/resolve/', audit_views.resolve_alert, name='resolve_alert'),
    
    # APIs para dados do dashboard
    path('api/stats/', audit_views.audit_api_stats, name='api_stats'),
    
    # Detalhes de atividade do usuário
    path('user/<int:user_id>/', audit_views.user_activity_detail, name='user_activity'),
]