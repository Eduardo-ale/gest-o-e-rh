"""
Testes para sistema de monitoramento de saúde das integrações
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from django.test import TestCase
from django.core.cache import cache
from sistema_rh.integrations.health_monitor import (
    HealthCheck, IntegrationHealthMonitor, AlertManager
)


class TestHealthCheck(TestCase):
    """Testes para verificação de saúde individual"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.mock_client = Mock()
        self.health_check = HealthCheck('test_api', self.mock_client, 'health_check_method')
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    def test_health_check_success(self):
        """Testa verificação de saúde bem-sucedida"""
        # Mock do método de verificação
        self.mock_client.health_check_method.return_value = True
        
        # Executar verificação
        result = self.health_check.check_health()
        
        # Verificar resultado
        self.assertEqual(result['name'], 'test_api')
        self.assertEqual(result['status'], 'HEALTHY')
        self.assertIsNotNone(result['last_check'])
        self.assertIsNotNone(result['response_time'])
        self.assertIsNone(result['error_message'])
    
    def test_health_check_failure(self):
        """Testa verificação de saúde com falha"""
        # Mock do método de verificação com falha
        self.mock_client.health_check_method.return_value = False
        
        # Executar verificação
        result = self.health_check.check_health()
        
        # Verificar resultado
        self.assertEqual(result['status'], 'UNHEALTHY')
        self.assertIsNone(result['error_message'])
    
    def test_health_check_exception(self):
        """Testa verificação de saúde com exceção"""
        # Mock do método de verificação com exceção
        self.mock_client.health_check_method.side_effect = Exception("Connection failed")
        
        # Executar verificação
        result = self.health_check.check_health()
        
        # Verificar resultado
        self.assertEqual(result['status'], 'UNHEALTHY')
        self.assertEqual(result['error_message'], 'Connection failed')
    
    def test_get_status_without_check(self):
        """Testa obtenção de status sem ter executado verificação"""
        result = self.health_check.get_status()
        
        # Verificar resultado inicial
        self.assertEqual(result['status'], 'UNKNOWN')
        self.assertIsNone(result['last_check'])
        self.assertIsNone(result['response_time'])


class TestIntegrationHealthMonitor(TestCase):
    """Testes para monitor de saúde das integrações"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    @patch('sistema_rh.integrations.health_monitor.BankingAPIClient')
    @patch('sistema_rh.integrations.health_monitor.eSocialClient')
    @patch('sistema_rh.integrations.health_monitor.ReceitaFederalClient')
    def test_setup_health_checks(self, mock_receita, mock_esocial, mock_banking):
        """Testa configuração das verificações de saúde"""
        # Mock dos clientes
        mock_banking.return_value = Mock()
        mock_esocial.return_value = Mock()
        mock_receita.return_value = Mock()
        
        # Criar monitor
        monitor = IntegrationHealthMonitor()
        
        # Verificar se health checks foram configurados
        self.assertEqual(len(monitor.health_checks), 3)
        
        # Verificar nomes das integrações
        integration_names = [hc.name for hc in monitor.health_checks]
        self.assertIn('banking_api', integration_names)
        self.assertIn('esocial_api', integration_names)
        self.assertIn('receita_federal_api', integration_names)
    
    @patch('sistema_rh.integrations.health_monitor.BankingAPIClient')
    def test_check_all_integrations_healthy(self, mock_banking):
        """Testa verificação de todas as integrações saudáveis"""
        # Mock do cliente bancário
        mock_client = Mock()
        mock_client._health_check.return_value = True
        mock_banking.return_value = mock_client
        
        # Criar monitor com apenas uma integração para simplificar
        monitor = IntegrationHealthMonitor()
        monitor.health_checks = [
            HealthCheck('banking_api', mock_client, '_health_check')
        ]
        
        # Executar verificação
        result = monitor.check_all_integrations()
        
        # Verificar resultado
        self.assertEqual(result['overall_status'], 'HEALTHY')
        self.assertEqual(result['healthy_count'], 1)
        self.assertEqual(result['unhealthy_count'], 0)
        self.assertEqual(len(result['integrations']), 1)
        self.assertEqual(result['integrations'][0]['status'], 'HEALTHY')
    
    @patch('sistema_rh.integrations.health_monitor.BankingAPIClient')
    def test_check_all_integrations_unhealthy(self, mock_banking):
        """Testa verificação com integrações não saudáveis"""
        # Mock do cliente bancário com falha
        mock_client = Mock()
        mock_client._health_check.side_effect = Exception("API down")
        mock_banking.return_value = mock_client
        
        # Criar monitor
        monitor = IntegrationHealthMonitor()
        monitor.health_checks = [
            HealthCheck('banking_api', mock_client, '_health_check')
        ]
        
        # Executar verificação
        result = monitor.check_all_integrations()
        
        # Verificar resultado
        self.assertEqual(result['overall_status'], 'UNHEALTHY')
        self.assertEqual(result['healthy_count'], 0)
        self.assertEqual(result['unhealthy_count'], 1)
        self.assertEqual(result['integrations'][0]['status'], 'UNHEALTHY')
    
    @patch('sistema_rh.integrations.health_monitor.BankingAPIClient')
    @patch('sistema_rh.integrations.health_monitor.eSocialClient')
    def test_check_all_integrations_degraded(self, mock_esocial, mock_banking):
        """Testa verificação com status degradado (algumas saudáveis, outras não)"""
        # Mock dos clientes - um saudável, outro não
        mock_banking_client = Mock()
        mock_banking_client._health_check.return_value = True
        mock_banking.return_value = mock_banking_client
        
        mock_esocial_client = Mock()
        mock_esocial_client._health_check.side_effect = Exception("Timeout")
        mock_esocial.return_value = mock_esocial_client
        
        # Criar monitor
        monitor = IntegrationHealthMonitor()
        monitor.health_checks = [
            HealthCheck('banking_api', mock_banking_client, '_health_check'),
            HealthCheck('esocial_api', mock_esocial_client, '_health_check')
        ]
        
        # Executar verificação
        result = monitor.check_all_integrations()
        
        # Verificar resultado
        self.assertEqual(result['overall_status'], 'DEGRADED')
        self.assertEqual(result['healthy_count'], 1)
        self.assertEqual(result['unhealthy_count'], 1)
    
    def test_get_cached_status(self):
        """Testa obtenção de status em cache"""
        # Definir status no cache
        cached_status = {
            'overall_status': 'HEALTHY',
            'timestamp': '2024-01-15T10:30:00Z'
        }
        cache.set('integration_health_status', cached_status, 300)
        
        # Criar monitor e obter status
        monitor = IntegrationHealthMonitor()
        result = monitor.get_cached_status()
        
        # Verificar resultado
        self.assertEqual(result['overall_status'], 'HEALTHY')
        self.assertEqual(result['timestamp'], '2024-01-15T10:30:00Z')
    
    @patch('sistema_rh.integrations.health_monitor.BankingAPIClient')
    def test_get_integration_status(self, mock_banking):
        """Testa obtenção de status de integração específica"""
        # Mock do cliente
        mock_client = Mock()
        mock_banking.return_value = mock_client
        
        # Criar monitor
        monitor = IntegrationHealthMonitor()
        monitor.health_checks = [
            HealthCheck('banking_api', mock_client, '_health_check')
        ]
        
        # Obter status específico
        result = monitor.get_integration_status('banking_api')
        
        # Verificar resultado
        self.assertIsNotNone(result)
        self.assertEqual(result['name'], 'banking_api')
        self.assertEqual(result['status'], 'UNKNOWN')  # Não executou check ainda
    
    def test_get_integration_status_not_found(self):
        """Testa obtenção de status de integração inexistente"""
        monitor = IntegrationHealthMonitor()
        monitor.health_checks = []
        
        result = monitor.get_integration_status('nonexistent_api')
        
        self.assertIsNone(result)


class TestAlertManager(TestCase):
    """Testes para gerenciador de alertas"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.alert_manager = AlertManager()
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    def test_check_alerts_integration_down(self):
        """Testa geração de alerta para integração inativa"""
        # Status com integração inativa
        health_status = {
            'integrations': [
                {
                    'name': 'banking_api',
                    'status': 'UNHEALTHY',
                    'error_message': 'Connection timeout',
                    'response_time': 2.5
                }
            ]
        }
        
        # Verificar alertas
        alerts = self.alert_manager.check_alerts(health_status)
        
        # Verificar resultado
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]['type'], 'INTEGRATION_DOWN')
        self.assertEqual(alerts[0]['severity'], 'CRITICAL')
        self.assertEqual(alerts[0]['integration'], 'banking_api')
    
    def test_check_alerts_high_response_time(self):
        """Testa geração de alerta para tempo de resposta alto"""
        # Status com tempo de resposta alto
        health_status = {
            'integrations': [
                {
                    'name': 'esocial_api',
                    'status': 'HEALTHY',
                    'response_time': 8.5,  # Acima do threshold de 5s
                    'error_message': None
                }
            ]
        }
        
        # Verificar alertas
        alerts = self.alert_manager.check_alerts(health_status)
        
        # Verificar resultado
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]['type'], 'HIGH_RESPONSE_TIME')
        self.assertEqual(alerts[0]['severity'], 'WARNING')
        self.assertEqual(alerts[0]['integration'], 'esocial_api')
    
    def test_check_alerts_multiple_issues(self):
        """Testa geração de múltiplos alertas"""
        # Status com múltiplos problemas
        health_status = {
            'integrations': [
                {
                    'name': 'banking_api',
                    'status': 'UNHEALTHY',
                    'error_message': 'API down',
                    'response_time': 0
                },
                {
                    'name': 'esocial_api',
                    'status': 'HEALTHY',
                    'response_time': 7.0,
                    'error_message': None
                }
            ]
        }
        
        # Verificar alertas
        alerts = self.alert_manager.check_alerts(health_status)
        
        # Verificar resultado
        self.assertEqual(len(alerts), 2)
        
        # Verificar tipos de alerta
        alert_types = [alert['type'] for alert in alerts]
        self.assertIn('INTEGRATION_DOWN', alert_types)
        self.assertIn('HIGH_RESPONSE_TIME', alert_types)
    
    def test_get_active_alerts_empty(self):
        """Testa obtenção de alertas quando não há nenhum"""
        alerts = self.alert_manager.get_active_alerts()
        self.assertEqual(len(alerts), 0)
    
    def test_get_active_alerts_with_data(self):
        """Testa obtenção de alertas ativos"""
        # Definir alertas no cache
        test_alerts = [
            {
                'type': 'INTEGRATION_DOWN',
                'integration': 'banking_api',
                'timestamp': '2024-01-15T10:30:00Z'
            }
        ]
        cache.set('integration_alerts', test_alerts, 3600)
        
        # Obter alertas
        alerts = self.alert_manager.get_active_alerts()
        
        # Verificar resultado
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]['type'], 'INTEGRATION_DOWN')
    
    def test_clear_alerts_all(self):
        """Testa limpeza de todos os alertas"""
        # Definir alertas no cache
        test_alerts = [
            {'type': 'INTEGRATION_DOWN', 'integration': 'banking_api'},
            {'type': 'HIGH_RESPONSE_TIME', 'integration': 'esocial_api'}
        ]
        cache.set('integration_alerts', test_alerts, 3600)
        
        # Limpar todos os alertas
        self.alert_manager.clear_alerts()
        
        # Verificar se foram limpos
        alerts = self.alert_manager.get_active_alerts()
        self.assertEqual(len(alerts), 0)
    
    def test_clear_alerts_specific_integration(self):
        """Testa limpeza de alertas de integração específica"""
        # Definir alertas no cache
        test_alerts = [
            {'type': 'INTEGRATION_DOWN', 'integration': 'banking_api'},
            {'type': 'HIGH_RESPONSE_TIME', 'integration': 'esocial_api'}
        ]
        cache.set('integration_alerts', test_alerts, 3600)
        
        # Limpar alertas de uma integração específica
        self.alert_manager.clear_alerts('banking_api')
        
        # Verificar se apenas os alertas da integração específica foram removidos
        alerts = self.alert_manager.get_active_alerts()
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]['integration'], 'esocial_api')


@pytest.mark.integration
class TestHealthMonitorE2E:
    """Testes end-to-end do sistema de monitoramento"""
    
    def setup_method(self):
        """Configuração para cada teste"""
        cache.clear()
    
    def teardown_method(self):
        """Limpeza após cada teste"""
        cache.clear()
    
    @patch('sistema_rh.integrations.health_monitor.BankingAPIClient')
    @patch('sistema_rh.integrations.health_monitor.eSocialClient')
    def test_complete_monitoring_flow(self, mock_esocial, mock_banking):
        """Testa fluxo completo de monitoramento com alertas"""
        # Mock dos clientes - um saudável, outro com problema
        mock_banking_client = Mock()
        mock_banking_client._health_check.return_value = True
        mock_banking.return_value = mock_banking_client
        
        mock_esocial_client = Mock()
        mock_esocial_client._health_check.side_effect = Exception("Service unavailable")
        mock_esocial.return_value = mock_esocial_client
        
        # Criar monitor e gerenciador de alertas
        monitor = IntegrationHealthMonitor()
        monitor.health_checks = [
            HealthCheck('banking_api', mock_banking_client, '_health_check'),
            HealthCheck('esocial_api', mock_esocial_client, '_health_check')
        ]
        
        alert_manager = AlertManager()
        
        # Executar verificação completa
        health_status = monitor.check_all_integrations()
        alerts = alert_manager.check_alerts(health_status)
        
        # Verificar status geral
        assert health_status['overall_status'] == 'DEGRADED'
        assert health_status['healthy_count'] == 1
        assert health_status['unhealthy_count'] == 1
        
        # Verificar alertas gerados
        assert len(alerts) == 1
        assert alerts[0]['type'] == 'INTEGRATION_DOWN'
        assert alerts[0]['integration'] == 'esocial_api'
        
        # Verificar se alertas foram salvos
        active_alerts = alert_manager.get_active_alerts()
        assert len(active_alerts) == 1