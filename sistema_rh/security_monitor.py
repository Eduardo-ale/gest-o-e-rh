"""
Sistema de monitoramento de segurança e detecção de ações suspeitas.
"""
from django.utils import timezone
from django.contrib.auth.models import User
from django.db.models import Count, Q
from datetime import timedelta
from .models import AuditLog, SecurityAlert
from .logging_config import audit_logger
import logging


class SecurityMonitor:
    """Monitor de segurança para detectar ações suspeitas."""
    
    def __init__(self):
        self.logger = logging.getLogger('sistema_rh.security')
    
    def check_suspicious_activity(self, user=None, ip_address=None):
        """
        Verifica atividades suspeitas e gera alertas quando necessário.
        
        Args:
            user: Usuário específico para verificar (opcional)
            ip_address: IP específico para verificar (opcional)
        """
        now = timezone.now()
        
        # Verifica diferentes tipos de atividades suspeitas
        self._check_multiple_failed_logins(user, ip_address, now)
        self._check_unusual_access_patterns(user, now)
        self._check_bulk_operations(user, now)
        self._check_after_hours_access(user, now)
        self._check_privilege_escalation(user, now)
        self._check_data_export_anomalies(user, now)
        self._check_ip_geolocation_anomalies(ip_address, now)
    
    def _check_multiple_failed_logins(self, user, ip_address, now):
        """Detecta múltiplas tentativas de login falhadas."""
        time_window = now - timedelta(minutes=15)
        
        # Por usuário
        if user:
            failed_logins = AuditLog.objects.filter(
                user=user,
                action='LOGIN',
                success=False,
                timestamp__gte=time_window
            ).count()
            
            if failed_logins >= 5:
                self._create_alert(
                    alert_type='MULTIPLE_FAILED_LOGINS_USER',
                    severity='HIGH',
                    user=user,
                    description=f'Usuário {user.username} teve {failed_logins} tentativas de login falhadas em 15 minutos',
                    details={
                        'failed_attempts': failed_logins,
                        'time_window': '15 minutes',
                        'threshold': 5
                    }
                )
        
        # Por IP
        if ip_address:
            failed_logins_ip = AuditLog.objects.filter(
                ip_address=ip_address,
                action='LOGIN',
                success=False,
                timestamp__gte=time_window
            ).count()
            
            if failed_logins_ip >= 10:
                self._create_alert(
                    alert_type='MULTIPLE_FAILED_LOGINS_IP',
                    severity='CRITICAL',
                    ip_address=ip_address,
                    description=f'IP {ip_address} teve {failed_logins_ip} tentativas de login falhadas em 15 minutos',
                    details={
                        'failed_attempts': failed_logins_ip,
                        'time_window': '15 minutes',
                        'threshold': 10
                    }
                )
    
    def _check_unusual_access_patterns(self, user, now):
        """Detecta padrões de acesso incomuns."""
        if not user:
            return
        
        # Verifica acesso de múltiplos IPs em pouco tempo
        time_window = now - timedelta(hours=1)
        unique_ips = AuditLog.objects.filter(
            user=user,
            timestamp__gte=time_window,
            ip_address__isnull=False
        ).values('ip_address').distinct().count()
        
        if unique_ips >= 3:
            self._create_alert(
                alert_type='MULTIPLE_IP_ACCESS',
                severity='MEDIUM',
                user=user,
                description=f'Usuário {user.username} acessou de {unique_ips} IPs diferentes em 1 hora',
                details={
                    'unique_ips': unique_ips,
                    'time_window': '1 hour',
                    'threshold': 3
                }
            )
        
        # Verifica velocidade de ações (possível bot)
        actions_per_minute = AuditLog.objects.filter(
            user=user,
            timestamp__gte=now - timedelta(minutes=1)
        ).count()
        
        if actions_per_minute >= 30:
            self._create_alert(
                alert_type='HIGH_FREQUENCY_ACTIONS',
                severity='HIGH',
                user=user,
                description=f'Usuário {user.username} executou {actions_per_minute} ações em 1 minuto',
                details={
                    'actions_per_minute': actions_per_minute,
                    'threshold': 30
                }
            )
    
    def _check_bulk_operations(self, user, now):
        """Detecta operações em massa suspeitas."""
        if not user:
            return
        
        time_window = now - timedelta(minutes=10)
        
        # Verifica operações de DELETE em massa
        delete_operations = AuditLog.objects.filter(
            user=user,
            action='DELETE',
            timestamp__gte=time_window
        ).count()
        
        if delete_operations >= 10:
            self._create_alert(
                alert_type='BULK_DELETE_OPERATIONS',
                severity='CRITICAL',
                user=user,
                description=f'Usuário {user.username} executou {delete_operations} operações de exclusão em 10 minutos',
                details={
                    'delete_count': delete_operations,
                    'time_window': '10 minutes',
                    'threshold': 10
                }
            )
        
        # Verifica exportações em massa
        export_operations = AuditLog.objects.filter(
            user=user,
            action='EXPORT',
            timestamp__gte=time_window
        ).count()
        
        if export_operations >= 5:
            self._create_alert(
                alert_type='BULK_EXPORT_OPERATIONS',
                severity='HIGH',
                user=user,
                description=f'Usuário {user.username} executou {export_operations} operações de exportação em 10 minutos',
                details={
                    'export_count': export_operations,
                    'time_window': '10 minutes',
                    'threshold': 5
                }
            )
    
    def _check_after_hours_access(self, user, now):
        """Detecta acesso fora do horário comercial."""
        if not user:
            return
        
        # Define horário comercial (8h às 18h, segunda a sexta)
        hour = now.hour
        weekday = now.weekday()  # 0 = segunda, 6 = domingo
        
        is_after_hours = (
            hour < 8 or hour > 18 or  # Fora do horário 8-18
            weekday >= 5  # Final de semana
        )
        
        if is_after_hours:
            # Verifica se há atividade significativa fora do horário
            time_window = now - timedelta(hours=1)
            actions_count = AuditLog.objects.filter(
                user=user,
                timestamp__gte=time_window
            ).count()
            
            if actions_count >= 10:
                self._create_alert(
                    alert_type='AFTER_HOURS_ACCESS',
                    severity='MEDIUM',
                    user=user,
                    description=f'Usuário {user.username} teve atividade significativa fora do horário comercial',
                    details={
                        'actions_count': actions_count,
                        'hour': hour,
                        'weekday': weekday,
                        'time_window': '1 hour'
                    }
                )
    
    def _check_privilege_escalation(self, user, now):
        """Detecta tentativas de escalação de privilégios."""
        if not user:
            return
        
        time_window = now - timedelta(hours=1)
        
        # Verifica acesso a recursos administrativos por usuários não-admin
        if not user.is_superuser:
            admin_actions = AuditLog.objects.filter(
                user=user,
                resource='ADMIN',
                timestamp__gte=time_window
            ).count()
            
            if admin_actions > 0:
                self._create_alert(
                    alert_type='PRIVILEGE_ESCALATION_ATTEMPT',
                    severity='CRITICAL',
                    user=user,
                    description=f'Usuário não-admin {user.username} tentou acessar recursos administrativos',
                    details={
                        'admin_actions': admin_actions,
                        'user_is_superuser': user.is_superuser
                    }
                )
    
    def _check_data_export_anomalies(self, user, now):
        """Detecta anomalias em exportação de dados."""
        if not user:
            return
        
        # Verifica exportações de dados sensíveis
        time_window = now - timedelta(days=1)
        sensitive_exports = AuditLog.objects.filter(
            user=user,
            action='EXPORT',
            resource__in=['PAYROLL', 'EMPLOYEE'],
            timestamp__gte=time_window
        ).count()
        
        if sensitive_exports >= 3:
            self._create_alert(
                alert_type='SENSITIVE_DATA_EXPORT',
                severity='HIGH',
                user=user,
                description=f'Usuário {user.username} exportou dados sensíveis {sensitive_exports} vezes em 24 horas',
                details={
                    'sensitive_exports': sensitive_exports,
                    'time_window': '24 hours',
                    'threshold': 3
                }
            )
    
    def _check_ip_geolocation_anomalies(self, ip_address, now):
        """Detecta anomalias de geolocalização (implementação básica)."""
        if not ip_address:
            return
        
        # Esta é uma implementação básica
        # Em produção, você integraria com um serviço de geolocalização
        time_window = now - timedelta(hours=6)
        
        # Verifica se o IP teve muita atividade recente
        ip_activity = AuditLog.objects.filter(
            ip_address=ip_address,
            timestamp__gte=time_window
        ).count()
        
        if ip_activity >= 100:
            self._create_alert(
                alert_type='HIGH_ACTIVITY_IP',
                severity='MEDIUM',
                ip_address=ip_address,
                description=f'IP {ip_address} teve atividade muito alta ({ip_activity} ações em 6 horas)',
                details={
                    'ip_activity': ip_activity,
                    'time_window': '6 hours',
                    'threshold': 100
                }
            )
    
    def _create_alert(self, alert_type, severity, user=None, ip_address=None, description='', details=None):
        """Cria um alerta de segurança."""
        try:
            # Verifica se já existe um alerta similar recente (evita spam)
            recent_time = timezone.now() - timedelta(hours=1)
            existing_alert = SecurityAlert.objects.filter(
                alert_type=alert_type,
                user=user,
                ip_address=ip_address,
                created_at__gte=recent_time,
                status='OPEN'
            ).exists()
            
            if existing_alert:
                return  # Não cria alerta duplicado
            
            alert = SecurityAlert.objects.create(
                alert_type=alert_type,
                severity=severity,
                user=user,
                ip_address=ip_address,
                description=description,
                details=details or {}
            )
            
            # Log do alerta criado
            audit_logger.log_security_event(
                event_type='SECURITY_ALERT_CREATED',
                user=user,
                details={
                    'alert_id': alert.id,
                    'alert_type': alert_type,
                    'severity': severity,
                    'description': description
                },
                ip_address=ip_address,
                severity=severity
            )
            
            self.logger.warning(f"Alerta de segurança criado: {alert_type} - {description}")
            
            # Aqui você pode adicionar notificações (email, Slack, etc.)
            self._notify_administrators(alert)
            
        except Exception as e:
            self.logger.error(f"Erro ao criar alerta de segurança: {str(e)}")
    
    def _notify_administrators(self, alert):
        """Notifica administradores sobre o alerta (implementação básica)."""
        # Esta é uma implementação básica
        # Em produção, você implementaria notificações por email, Slack, etc.
        
        if alert.severity in ['HIGH', 'CRITICAL']:
            self.logger.critical(
                f"ALERTA CRÍTICO: {alert.alert_type} - {alert.description}"
            )
        
        # Aqui você pode adicionar:
        # - Envio de email para administradores
        # - Notificação via Slack/Teams
        # - SMS para alertas críticos
        # - Webhook para sistemas externos


# Instância global do monitor de segurança
security_monitor = SecurityMonitor()


def check_request_security(request, response=None):
    """
    Função utilitária para verificar segurança de uma requisição.
    Deve ser chamada pelo middleware ou views.
    """
    try:
        user = request.user if hasattr(request, 'user') and request.user.is_authenticated else None
        ip_address = request.META.get('REMOTE_ADDR')
        
        security_monitor.check_suspicious_activity(user=user, ip_address=ip_address)
        
    except Exception as e:
        logging.getLogger('sistema_rh.security').error(
            f"Erro na verificação de segurança: {str(e)}"
        )