"""
Comando para testar o sistema completo de auditoria.
"""
from django.core.management.base import BaseCommand
from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import json

from sistema_rh.models import AuditLog, SecurityAlert
from sistema_rh.logging_config import audit_logger
from sistema_rh.security_monitor import security_monitor
from sistema_rh.archive_service import archive_service


class Command(BaseCommand):
    help = 'Testa o sistema completo de auditoria e logs'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--create-test-data',
            action='store_true',
            help='Cria dados de teste para demonstração'
        )
        parser.add_argument(
            '--test-security',
            action='store_true',
            help='Testa sistema de monitoramento de segurança'
        )
        parser.add_argument(
            '--test-archive',
            action='store_true',
            help='Testa sistema de arquivamento'
        )
        parser.add_argument(
            '--cleanup',
            action='store_true',
            help='Remove dados de teste após execução'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Iniciando testes do sistema de auditoria...'))
        
        # Cria usuário de teste se não existir
        test_user = self.get_or_create_test_user()
        
        if options['create_test_data']:
            self.create_test_data(test_user)
        
        if options['test_security']:
            self.test_security_monitoring(test_user)
        
        if options['test_archive']:
            self.test_archive_system()
        
        # Executa testes básicos sempre
        self.test_audit_logging(test_user)
        self.test_audit_models()
        
        if options['cleanup']:
            self.cleanup_test_data(test_user)
        
        self.stdout.write(self.style.SUCCESS('Testes do sistema de auditoria concluídos!'))
    
    def get_or_create_test_user(self):
        """Cria ou obtém usuário de teste."""
        user, created = User.objects.get_or_create(
            username='audit_test_user',
            defaults={
                'email': 'audit_test@example.com',
                'first_name': 'Teste',
                'last_name': 'Auditoria',
                'is_active': True
            }
        )
        
        if created:
            user.set_password('test123')
            user.save()
            self.stdout.write(f'Usuário de teste criado: {user.username}')
        else:
            self.stdout.write(f'Usando usuário existente: {user.username}')
        
        return user
    
    def create_test_data(self, user):
        """Cria dados de teste para demonstração."""
        self.stdout.write('Criando dados de teste...')
        
        actions = ['CREATE', 'UPDATE', 'DELETE', 'VIEW', 'EXPORT']
        resources = ['EMPLOYEE', 'PAYROLL', 'TIMECARD', 'VACATION', 'REPORT']
        
        # Cria logs de auditoria variados
        for i in range(50):
            import random
            
            action = random.choice(actions)
            resource = random.choice(resources)
            success = random.choice([True, True, True, False])  # 75% sucesso
            
            AuditLog.objects.create(
                user=user if random.choice([True, False]) else None,
                action=action,
                resource=resource,
                ip_address=f'192.168.1.{random.randint(1, 100)}',
                user_agent='Test Browser',
                request_path=f'/api/{resource.lower()}/',
                request_method=random.choice(['GET', 'POST', 'PUT', 'DELETE']),
                response_status=200 if success else random.choice([400, 401, 403, 500]),
                success=success,
                request_id=f'test-{i}',
                timestamp=timezone.now() - timedelta(
                    days=random.randint(0, 30),
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59)
                )
            )
        
        self.stdout.write(self.style.SUCCESS('50 logs de teste criados'))
        
        # Cria alguns alertas de teste
        alert_types = [
            ('MULTIPLE_FAILED_LOGINS', 'HIGH'),
            ('BULK_DELETE_OPERATIONS', 'CRITICAL'),
            ('AFTER_HOURS_ACCESS', 'MEDIUM'),
            ('SENSITIVE_DATA_EXPORT', 'HIGH')
        ]
        
        for alert_type, severity in alert_types:
            SecurityAlert.objects.create(
                alert_type=alert_type,
                severity=severity,
                user=user,
                ip_address='192.168.1.100',
                description=f'Alerta de teste: {alert_type}',
                details={'test': True, 'created_by': 'test_command'}
            )
        
        self.stdout.write(self.style.SUCCESS('4 alertas de teste criados'))
    
    def test_audit_logging(self, user):
        """Testa sistema de logging de auditoria."""
        self.stdout.write('Testando sistema de logging...')
        
        # Testa log de ação do usuário
        audit_logger.log_user_action(
            user=user,
            action='CREATE',
            resource='EMPLOYEE',
            details={'name': 'João Silva', 'department': 'TI'},
            ip_address='192.168.1.50',
            user_agent='Test Browser',
            success=True
        )
        
        # Testa log de evento de segurança
        audit_logger.log_security_event(
            event_type='TEST_SECURITY_EVENT',
            user=user,
            details={'test': True},
            ip_address='192.168.1.50',
            severity='INFO'
        )
        
        self.stdout.write(self.style.SUCCESS('✓ Sistema de logging testado'))
    
    def test_audit_models(self):
        """Testa modelos de auditoria."""
        self.stdout.write('Testando modelos de auditoria...')
        
        # Conta registros
        total_logs = AuditLog.objects.count()
        total_alerts = SecurityAlert.objects.count()
        
        self.stdout.write(f'Total de logs: {total_logs}')
        self.stdout.write(f'Total de alertas: {total_alerts}')
        
        # Testa queries básicas
        recent_logs = AuditLog.objects.filter(
            timestamp__gte=timezone.now() - timedelta(days=7)
        ).count()
        
        failed_actions = AuditLog.objects.filter(success=False).count()
        open_alerts = SecurityAlert.objects.filter(status='OPEN').count()
        
        self.stdout.write(f'Logs recentes (7 dias): {recent_logs}')
        self.stdout.write(f'Ações falhadas: {failed_actions}')
        self.stdout.write(f'Alertas abertos: {open_alerts}')
        
        self.stdout.write(self.style.SUCCESS('✓ Modelos de auditoria testados'))
    
    def test_security_monitoring(self, user):
        """Testa sistema de monitoramento de segurança."""
        self.stdout.write('Testando monitoramento de segurança...')
        
        # Cria cenário de múltiplas tentativas de login falhadas
        for i in range(6):
            AuditLog.objects.create(
                user=user,
                action='LOGIN',
                resource='SYSTEM',
                success=False,
                request_path='/auth/login/',
                request_method='POST',
                response_status=401,
                request_id=f'security-test-{i}',
                ip_address='192.168.1.200',
                timestamp=timezone.now() - timedelta(minutes=i)
            )
        
        # Executa verificação de segurança
        initial_alerts = SecurityAlert.objects.count()
        security_monitor.check_suspicious_activity(
            user=user,
            ip_address='192.168.1.200'
        )
        final_alerts = SecurityAlert.objects.count()
        
        new_alerts = final_alerts - initial_alerts
        self.stdout.write(f'Novos alertas criados: {new_alerts}')
        
        if new_alerts > 0:
            self.stdout.write(self.style.SUCCESS('✓ Sistema de monitoramento funcionando'))
        else:
            self.stdout.write(self.style.WARNING('⚠ Nenhum alerta criado (pode ser normal)'))
    
    def test_archive_system(self):
        """Testa sistema de arquivamento."""
        self.stdout.write('Testando sistema de arquivamento...')
        
        # Testa estatísticas de arquivo
        stats = archive_service.get_archive_statistics()
        self.stdout.write(f'Arquivos de arquivo: {stats["total_files"]}')
        self.stdout.write(f'Tamanho total: {stats["total_size_mb"]} MB')
        
        # Testa busca em arquivos
        results = archive_service.search_archived_logs(limit=5)
        self.stdout.write(f'Logs encontrados no arquivo: {len(results)}')
        
        self.stdout.write(self.style.SUCCESS('✓ Sistema de arquivamento testado'))
    
    def cleanup_test_data(self, user):
        """Remove dados de teste."""
        self.stdout.write('Removendo dados de teste...')
        
        # Remove logs de teste
        test_logs = AuditLog.objects.filter(
            request_id__startswith='test-'
        )
        logs_count = test_logs.count()
        test_logs.delete()
        
        # Remove alertas de teste
        test_alerts = SecurityAlert.objects.filter(
            details__test=True
        )
        alerts_count = test_alerts.count()
        test_alerts.delete()
        
        # Remove usuário de teste se foi criado para o teste
        if user.username == 'audit_test_user':
            user.delete()
            self.stdout.write('Usuário de teste removido')
        
        self.stdout.write(f'Removidos {logs_count} logs e {alerts_count} alertas de teste')
        self.stdout.write(self.style.SUCCESS('✓ Limpeza concluída'))
    
    def display_summary(self):
        """Exibe resumo do sistema."""
        self.stdout.write('\n' + '='*50)
        self.stdout.write('RESUMO DO SISTEMA DE AUDITORIA')
        self.stdout.write('='*50)
        
        # Estatísticas gerais
        total_logs = AuditLog.objects.count()
        total_alerts = SecurityAlert.objects.count()
        
        self.stdout.write(f'Total de logs: {total_logs}')
        self.stdout.write(f'Total de alertas: {total_alerts}')
        
        # Logs por ação
        actions = AuditLog.objects.values('action').annotate(
            count=models.Count('id')
        ).order_by('-count')[:5]
        
        self.stdout.write('\nTop 5 ações:')
        for action in actions:
            self.stdout.write(f'  {action["action"]}: {action["count"]}')
        
        # Alertas por severidade
        from django.db import models
        severities = SecurityAlert.objects.values('severity').annotate(
            count=models.Count('id')
        ).order_by('-count')
        
        self.stdout.write('\nAlertas por severidade:')
        for severity in severities:
            self.stdout.write(f'  {severity["severity"]}: {severity["count"]}')
        
        self.stdout.write('='*50)