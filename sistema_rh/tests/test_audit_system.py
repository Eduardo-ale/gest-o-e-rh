"""
Testes para o sistema completo de auditoria e logs.
"""
import json
import tempfile
import os
from datetime import datetime, timedelta
from django.test import TestCase, RequestFactory, override_settings
from django.contrib.auth.models import User
from django.utils import timezone
from unittest.mock import patch, MagicMock

from sistema_rh.models import AuditLog, SecurityAlert
from sistema_rh.audit_middleware import AuditMiddleware
from sistema_rh.logging_config import AuditLogger, audit_logger
from sistema_rh.security_monitor import SecurityMonitor, security_monitor
from sistema_rh.archive_service import ArchiveService


class AuditLogModelTest(TestCase):
    """Testes para o modelo AuditLog."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_create_audit_log(self):
        """Testa criação de log de auditoria."""
        log = AuditLog.objects.create(
            user=self.user,
            action='CREATE',
            resource='EMPLOYEE',
            ip_address='192.168.1.1',
            user_agent='Test Browser',
            request_path='/api/employees/',
            request_method='POST',
            response_status=201,
            success=True,
            request_id='test-123'
        )
        
        self.assertEqual(log.user, self.user)
        self.assertEqual(log.action, 'CREATE')
        self.assertEqual(log.resource, 'EMPLOYEE')
        self.assertTrue(log.success)
        self.assertIsNotNone(log.timestamp)
    
    def test_audit_log_str_representation(self):
        """Testa representação string do log."""
        log = AuditLog.objects.create(
            user=self.user,
            action='UPDATE',
            resource='PAYROLL',
            request_path='/api/payroll/',
            request_method='PUT',
            response_status=200,
            request_id='test-456'
        )
        
        expected = f"{self.user.username} - Atualizar - Folha de Pagamento - {log.timestamp}"
        self.assertEqual(str(log), expected)


class SecurityAlertModelTest(TestCase):
    """Testes para o modelo SecurityAlert."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
    
    def test_create_security_alert(self):
        """Testa criação de alerta de segurança."""
        alert = SecurityAlert.objects.create(
            alert_type='MULTIPLE_FAILED_LOGINS',
            severity='HIGH',
            user=self.user,
            ip_address='192.168.1.1',
            description='Múltiplas tentativas de login falhadas',
            details={'attempts': 5}
        )
        
        self.assertEqual(alert.alert_type, 'MULTIPLE_FAILED_LOGINS')
        self.assertEqual(alert.severity, 'HIGH')
        self.assertEqual(alert.status, 'OPEN')
        self.assertEqual(alert.user, self.user)


class AuditLoggerTest(TestCase):
    """Testes para o AuditLogger."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.audit_logger = AuditLogger()
    
    @patch('sistema_rh.logging_config.logging.getLogger')
    def test_log_user_action(self, mock_get_logger):
        """Testa logging de ação do usuário."""
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger
        
        self.audit_logger.log_user_action(
            user=self.user,
            action='CREATE',
            resource='EMPLOYEE',
            details={'name': 'João Silva'},
            ip_address='192.168.1.1',
            success=True
        )
        
        mock_logger.log.assert_called_once()
        call_args = mock_logger.log.call_args
        self.assertEqual(call_args[0][0], 20)  # INFO level
        self.assertIn('User action: CREATE on EMPLOYEE', call_args[0][1])
    
    @patch('sistema_rh.logging_config.logging.getLogger')
    def test_log_security_event(self, mock_get_logger):
        """Testa logging de evento de segurança."""
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger
        
        self.audit_logger.log_security_event(
            event_type='LOGIN_FAILED',
            user=self.user,
            details={'reason': 'Invalid password'},
            severity='WARNING'
        )
        
        mock_logger.log.assert_called_once()
        call_args = mock_logger.log.call_args
        self.assertEqual(call_args[0][0], 30)  # WARNING level


class AuditMiddlewareTest(TestCase):
    """Testes para o AuditMiddleware."""
    
    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.middleware = AuditMiddleware(lambda request: None)
    
    def test_process_request(self):
        """Testa processamento da requisição."""
        request = self.factory.post('/api/employees/')
        request.user = self.user
        
        self.middleware.process_request(request)
        
        self.assertIsNotNone(request.audit_id)
        self.assertIsNotNone(request.client_ip)
        self.assertIsNotNone(request.user_agent)
    
    def test_determine_action(self):
        """Testa determinação da ação baseada no método."""
        self.assertEqual(self.middleware._determine_action('POST', '/api/employees/'), 'CREATE')
        self.assertEqual(self.middleware._determine_action('PUT', '/api/employees/1/'), 'UPDATE')
        self.assertEqual(self.middleware._determine_action('DELETE', '/api/employees/1/'), 'DELETE')
        self.assertEqual(self.middleware._determine_action('POST', '/auth/login/'), 'LOGIN')
    
    def test_determine_resource(self):
        """Testa determinação do recurso baseado no path."""
        self.assertEqual(self.middleware._determine_resource('/api/employee/'), 'EMPLOYEE')
        self.assertEqual(self.middleware._determine_resource('/api/payroll/'), 'PAYROLL')
        self.assertEqual(self.middleware._determine_resource('/api/vacation/'), 'VACATION')
        self.assertEqual(self.middleware._determine_resource('/admin/'), 'ADMIN')
    
    def test_sanitize_request_data(self):
        """Testa sanitização de dados sensíveis."""
        request = self.factory.post(
            '/api/employees/',
            data=json.dumps({
                'name': 'João Silva',
                'password': 'secret123',
                'cpf': '12345678901',
                'salary': 5000
            }),
            content_type='application/json'
        )
        
        sanitized = self.middleware._sanitize_request_data(request)
        
        self.assertEqual(sanitized['name'], 'João Silva')
        self.assertEqual(sanitized['password'], '[REDACTED]')
        self.assertEqual(sanitized['cpf'], '[REDACTED]')
        self.assertEqual(sanitized['salary'], '[REDACTED]')


class SecurityMonitorTest(TestCase):
    """Testes para o SecurityMonitor."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.monitor = SecurityMonitor()
    
    def test_check_multiple_failed_logins_user(self):
        """Testa detecção de múltiplas tentativas de login falhadas por usuário."""
        # Cria 5 tentativas de login falhadas
        for i in range(5):
            AuditLog.objects.create(
                user=self.user,
                action='LOGIN',
                resource='SYSTEM',
                success=False,
                request_path='/auth/login/',
                request_method='POST',
                response_status=401,
                request_id=f'test-{i}'
            )
        
        self.monitor._check_multiple_failed_logins(self.user, None, timezone.now())
        
        # Verifica se alerta foi criado
        alert = SecurityAlert.objects.filter(
            alert_type='MULTIPLE_FAILED_LOGINS_USER',
            user=self.user
        ).first()
        
        self.assertIsNotNone(alert)
        self.assertEqual(alert.severity, 'HIGH')
    
    def test_check_bulk_operations(self):
        """Testa detecção de operações em massa."""
        # Cria 10 operações de DELETE
        for i in range(10):
            AuditLog.objects.create(
                user=self.user,
                action='DELETE',
                resource='EMPLOYEE',
                success=True,
                request_path=f'/api/employees/{i}/',
                request_method='DELETE',
                response_status=204,
                request_id=f'test-{i}'
            )
        
        self.monitor._check_bulk_operations(self.user, timezone.now())
        
        # Verifica se alerta foi criado
        alert = SecurityAlert.objects.filter(
            alert_type='BULK_DELETE_OPERATIONS',
            user=self.user
        ).first()
        
        self.assertIsNotNone(alert)
        self.assertEqual(alert.severity, 'CRITICAL')
    
    def test_check_after_hours_access(self):
        """Testa detecção de acesso fora do horário."""
        # Simula acesso às 2h da manhã (fora do horário)
        night_time = timezone.now().replace(hour=2, minute=0, second=0)
        
        # Cria atividade significativa
        for i in range(10):
            AuditLog.objects.create(
                user=self.user,
                action='VIEW',
                resource='EMPLOYEE',
                success=True,
                request_path='/api/employees/',
                request_method='GET',
                response_status=200,
                request_id=f'test-{i}',
                timestamp=night_time
            )
        
        with patch('django.utils.timezone.now', return_value=night_time):
            self.monitor._check_after_hours_access(self.user, night_time)
        
        # Verifica se alerta foi criado
        alert = SecurityAlert.objects.filter(
            alert_type='AFTER_HOURS_ACCESS',
            user=self.user
        ).first()
        
        self.assertIsNotNone(alert)
        self.assertEqual(alert.severity, 'MEDIUM')


class ArchiveServiceTest(TestCase):
    """Testes para o ArchiveService."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        # Cria diretório temporário para testes
        self.temp_dir = tempfile.mkdtemp()
        self.archive_service = ArchiveService()
        self.archive_service.archive_dir = self.temp_dir
    
    def tearDown(self):
        # Limpa diretório temporário
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_search_archived_logs_empty(self):
        """Testa busca em arquivo vazio."""
        results = self.archive_service.search_archived_logs()
        self.assertEqual(results, [])
    
    def test_get_archive_statistics_empty(self):
        """Testa estatísticas de arquivo vazio."""
        stats = self.archive_service.get_archive_statistics()
        
        self.assertEqual(stats['total_files'], 0)
        self.assertEqual(stats['total_size_mb'], 0)
        self.assertIsNone(stats['oldest_archive'])
        self.assertIsNone(stats['newest_archive'])
    
    def test_read_archive_file(self):
        """Testa leitura de arquivo de arquivo."""
        # Cria arquivo de teste
        test_data = [
            {
                'id': 1,
                'user_id': self.user.id,
                'username': self.user.username,
                'action': 'CREATE',
                'resource': 'EMPLOYEE',
                'timestamp': '2024-01-01T10:00:00Z'
            }
        ]
        
        test_file = os.path.join(self.temp_dir, 'audit_logs_2024-01.json')
        with open(test_file, 'w') as f:
            json.dump(test_data, f)
        
        # Testa leitura
        logs = self.archive_service._read_archive_file(test_file)
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]['action'], 'CREATE')
    
    def test_matches_criteria(self):
        """Testa correspondência de critérios de busca."""
        log = {
            'user_id': self.user.id,
            'username': self.user.username,
            'action': 'CREATE',
            'resource': 'EMPLOYEE',
            'ip_address': '192.168.1.1',
            'timestamp': '2024-01-01T10:00:00Z'
        }
        
        # Testa correspondência exata
        self.assertTrue(
            self.archive_service._matches_criteria(
                log, None, None, self.user.id, None, 'CREATE', 'EMPLOYEE', None
            )
        )
        
        # Testa não correspondência
        self.assertFalse(
            self.archive_service._matches_criteria(
                log, None, None, 999, None, None, None, None
            )
        )


class AuditSystemIntegrationTest(TestCase):
    """Testes de integração do sistema completo de auditoria."""
    
    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
    
    def test_full_audit_flow(self):
        """Testa fluxo completo de auditoria."""
        # Simula requisição
        request = self.factory.post(
            '/api/employees/',
            data=json.dumps({'name': 'João Silva'}),
            content_type='application/json'
        )
        request.user = self.user
        
        # Processa com middleware
        middleware = AuditMiddleware(lambda req: None)
        middleware.process_request(request)
        
        # Simula resposta
        from django.http import JsonResponse
        response = JsonResponse({'id': 1, 'name': 'João Silva'}, status=201)
        
        # Processa resposta
        middleware.process_response(request, response)
        
        # Verifica se log foi criado
        log = AuditLog.objects.filter(user=self.user).first()
        self.assertIsNotNone(log)
        self.assertEqual(log.action, 'CREATE')
        self.assertEqual(log.response_status, 201)
        self.assertTrue(log.success)
    
    def test_security_monitoring_integration(self):
        """Testa integração com monitoramento de segurança."""
        # Cria múltiplas tentativas de login falhadas
        for i in range(6):
            AuditLog.objects.create(
                user=self.user,
                action='LOGIN',
                resource='SYSTEM',
                success=False,
                request_path='/auth/login/',
                request_method='POST',
                response_status=401,
                request_id=f'test-{i}',
                ip_address='192.168.1.1'
            )
        
        # Executa verificação de segurança
        security_monitor.check_suspicious_activity(
            user=self.user,
            ip_address='192.168.1.1'
        )
        
        # Verifica se alertas foram criados
        user_alert = SecurityAlert.objects.filter(
            alert_type='MULTIPLE_FAILED_LOGINS_USER'
        ).first()
        
        self.assertIsNotNone(user_alert)
        self.assertEqual(user_alert.severity, 'HIGH')
    
    @patch('sistema_rh.logging_config.audit_logger')
    def test_audit_logging_integration(self, mock_audit_logger):
        """Testa integração com sistema de logging."""
        # Simula ação do usuário
        audit_logger.log_user_action(
            user=self.user,
            action='DELETE',
            resource='EMPLOYEE',
            details={'employee_id': 123},
            success=True
        )
        
        # Verifica se foi chamado
        mock_audit_logger.log_user_action.assert_called_once()


if __name__ == '__main__':
    import django
    from django.conf import settings
    from django.test.utils import get_runner
    
    if not settings.configured:
        settings.configure(
            DEBUG=True,
            DATABASES={
                'default': {
                    'ENGINE': 'django.db.backends.sqlite3',
                    'NAME': ':memory:',
                }
            },
            INSTALLED_APPS=[
                'django.contrib.auth',
                'django.contrib.contenttypes',
                'sistema_rh',
            ],
            SECRET_KEY='test-secret-key',
            USE_TZ=True,
        )
    
    django.setup()
    TestRunner = get_runner(settings)
    test_runner = TestRunner()
    failures = test_runner.run_tests(['__main__'])