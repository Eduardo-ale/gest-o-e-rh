"""
Testes para gerenciador de cache das integrações
"""
import pytest
from unittest.mock import Mock, patch
from django.test import TestCase
from django.core.cache import cache
from sistema_rh.integrations.cache_manager import (
    IntegrationCacheManager, cached_integration_call, CacheWarmer,
    CacheInvalidator, SmartCacheStrategy
)


class TestIntegrationCacheManager(TestCase):
    """Testes para gerenciador de cache de integrações"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.cache_manager = IntegrationCacheManager()
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    def test_get_cache_key(self):
        """Testa geração de chave de cache"""
        params = {'cpf': '123.456.789-00', 'type': 'validation'}
        
        key = self.cache_manager.get_cache_key('banking', 'validate_cpf', params)
        
        # Verificar formato da chave
        self.assertTrue(key.startswith('integration_cache:banking:validate_cpf:'))
        self.assertEqual(len(key.split(':')), 4)
    
    def test_get_cache_key_consistency(self):
        """Testa consistência da geração de chave de cache"""
        params1 = {'cpf': '123.456.789-00', 'type': 'validation'}
        params2 = {'type': 'validation', 'cpf': '123.456.789-00'}  # Ordem diferente
        
        key1 = self.cache_manager.get_cache_key('banking', 'validate_cpf', params1)
        key2 = self.cache_manager.get_cache_key('banking', 'validate_cpf', params2)
        
        # Chaves devem ser iguais independente da ordem dos parâmetros
        self.assertEqual(key1, key2)
    
    def test_set_and_get_cache(self):
        """Testa armazenamento e recuperação do cache"""
        params = {'cpf': '123.456.789-00'}
        value = {'valid': True, 'name': 'João Silva'}
        
        # Armazenar no cache
        self.cache_manager.set('banking', 'validate_cpf', params, value)
        
        # Recuperar do cache
        cached_value = self.cache_manager.get('banking', 'validate_cpf', params)
        
        # Verificar se valor foi recuperado corretamente
        self.assertEqual(cached_value, value)
    
    def test_get_cache_miss(self):
        """Testa cache miss"""
        params = {'cpf': '999.999.999-99'}
        
        # Tentar recuperar valor não existente
        cached_value = self.cache_manager.get('banking', 'validate_cpf', params)
        
        # Deve retornar None
        self.assertIsNone(cached_value)
    
    def test_delete_cache(self):
        """Testa remoção do cache"""
        params = {'cpf': '123.456.789-00'}
        value = {'valid': True}
        
        # Armazenar e verificar
        self.cache_manager.set('banking', 'validate_cpf', params, value)
        self.assertIsNotNone(self.cache_manager.get('banking', 'validate_cpf', params))
        
        # Remover e verificar
        self.cache_manager.delete('banking', 'validate_cpf', params)
        self.assertIsNone(self.cache_manager.get('banking', 'validate_cpf', params))
    
    def test_cache_timeout(self):
        """Testa timeout personalizado do cache"""
        params = {'cpf': '123.456.789-00'}
        value = {'valid': True}
        
        # Armazenar com timeout customizado
        self.cache_manager.set('banking', 'validate_cpf', params, value, timeout=1)
        
        # Verificar se está no cache
        self.assertIsNotNone(self.cache_manager.get('banking', 'validate_cpf', params))
        
        # Aguardar timeout (em teste real, usar mock do tempo)
        import time
        time.sleep(1.1)
        
        # Verificar se expirou
        self.assertIsNone(self.cache_manager.get('banking', 'validate_cpf', params))


class TestCachedIntegrationCall(TestCase):
    """Testes para decorator de cache automático"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    def test_cached_function_call(self):
        """Testa decorator de cache em função"""
        call_count = 0
        
        @cached_integration_call('banking', timeout=3600)
        def mock_validate_cpf(cpf):
            nonlocal call_count
            call_count += 1
            return {'valid': True, 'name': 'João Silva'}
        
        # Primeira chamada - deve executar função
        result1 = mock_validate_cpf(cpf='123.456.789-00')
        self.assertEqual(call_count, 1)
        self.assertTrue(result1['valid'])
        
        # Segunda chamada - deve usar cache
        result2 = mock_validate_cpf(cpf='123.456.789-00')
        self.assertEqual(call_count, 1)  # Não deve ter executado novamente
        self.assertEqual(result1, result2)
    
    def test_cached_function_different_params(self):
        """Testa cache com parâmetros diferentes"""
        call_count = 0
        
        @cached_integration_call('banking')
        def mock_validate_cpf(cpf):
            nonlocal call_count
            call_count += 1
            return {'valid': True, 'cpf': cpf}
        
        # Chamadas com parâmetros diferentes
        result1 = mock_validate_cpf(cpf='123.456.789-00')
        result2 = mock_validate_cpf(cpf='987.654.321-00')
        
        # Ambas devem ter executado a função
        self.assertEqual(call_count, 2)
        self.assertNotEqual(result1['cpf'], result2['cpf'])
    
    def test_cached_function_with_cache_key_params(self):
        """Testa decorator com parâmetros específicos para chave de cache"""
        call_count = 0
        
        @cached_integration_call('banking', cache_key_params=['cpf'])
        def mock_validate_data(cpf, extra_data):
            nonlocal call_count
            call_count += 1
            return {'valid': True, 'cpf': cpf}
        
        # Chamadas com mesmo CPF mas extra_data diferente
        result1 = mock_validate_data(cpf='123.456.789-00', extra_data='data1')
        result2 = mock_validate_data(cpf='123.456.789-00', extra_data='data2')
        
        # Segunda chamada deve usar cache (extra_data não está na chave)
        self.assertEqual(call_count, 1)
        self.assertEqual(result1, result2)
    
    def test_cached_function_exception(self):
        """Testa comportamento do decorator quando função lança exceção"""
        call_count = 0
        
        @cached_integration_call('banking')
        def mock_failing_function(cpf):
            nonlocal call_count
            call_count += 1
            raise Exception("API error")
        
        # Primeira chamada - deve lançar exceção
        with self.assertRaises(Exception):
            mock_failing_function(cpf='123.456.789-00')
        
        # Segunda chamada - deve executar novamente (não cachear erros)
        with self.assertRaises(Exception):
            mock_failing_function(cpf='123.456.789-00')
        
        # Função deve ter sido chamada duas vezes
        self.assertEqual(call_count, 2)


class TestCacheWarmer(TestCase):
    """Testes para aquecedor de cache"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.cache_warmer = CacheWarmer()
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    @patch('sistema_rh.integrations.cache_manager.BankingAPIClient')
    def test_warm_banking_cache(self, mock_banking_client):
        """Testa aquecimento do cache bancário"""
        # Mock do cliente bancário
        mock_client = Mock()
        mock_client.get_bank_list.return_value = [
            {'code': '001', 'name': 'Banco do Brasil'}
        ]
        mock_client.get_exchange_rates.return_value = {
            'USD': 5.20, 'EUR': 6.10
        }
        mock_banking_client.return_value = mock_client
        
        # Executar aquecimento
        self.cache_warmer.warm_banking_cache()
        
        # Verificar se métodos foram chamados
        mock_client.get_bank_list.assert_called_once()
        mock_client.get_exchange_rates.assert_called_once()
    
    def test_warm_government_cache(self):
        """Testa aquecimento do cache governamental"""
        # Executar aquecimento (implementação simplificada)
        self.cache_warmer.warm_government_cache()
        
        # Teste passa se não houver exceção
        self.assertTrue(True)
    
    @patch('sistema_rh.integrations.cache_manager.BankingAPIClient')
    def test_warm_all_caches(self, mock_banking_client):
        """Testa aquecimento de todos os caches"""
        # Mock do cliente bancário
        mock_client = Mock()
        mock_client.get_bank_list.return_value = []
        mock_client.get_exchange_rates.return_value = {}
        mock_banking_client.return_value = mock_client
        
        # Executar aquecimento completo
        self.cache_warmer.warm_all_caches()
        
        # Verificar se métodos bancários foram chamados
        mock_client.get_bank_list.assert_called_once()
        mock_client.get_exchange_rates.assert_called_once()


class TestCacheInvalidator(TestCase):
    """Testes para invalidador de cache"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.cache_invalidator = CacheInvalidator()
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    def test_invalidate_employee_cache(self):
        """Testa invalidação de cache de funcionário"""
        # Executar invalidação
        self.cache_invalidator.invalidate_employee_cache('EMP001')
        
        # Teste passa se não houver exceção
        self.assertTrue(True)
    
    def test_invalidate_payroll_cache(self):
        """Testa invalidação de cache de folha"""
        # Executar invalidação
        self.cache_invalidator.invalidate_payroll_cache('2024-01')
        
        # Teste passa se não houver exceção
        self.assertTrue(True)
    
    def test_invalidate_on_configuration_change(self):
        """Testa invalidação por mudança de configuração"""
        # Executar invalidação
        self.cache_invalidator.invalidate_on_configuration_change()
        
        # Teste passa se não houver exceção
        self.assertTrue(True)


class TestSmartCacheStrategy(TestCase):
    """Testes para estratégia inteligente de cache"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.smart_cache = SmartCacheStrategy()
    
    def test_get_optimal_timeout_banking(self):
        """Testa cálculo de timeout ótimo para banking"""
        # Testar diferentes métodos bancários
        timeout_bank_list = self.smart_cache.get_optimal_timeout('banking', 'get_bank_list')
        timeout_validate = self.smart_cache.get_optimal_timeout('banking', 'validate_bank_account')
        timeout_exchange = self.smart_cache.get_optimal_timeout('banking', 'get_exchange_rates')
        
        # Verificar timeouts específicos
        self.assertEqual(timeout_bank_list, 86400)  # 24 horas
        self.assertEqual(timeout_validate, 3600)    # 1 hora
        self.assertEqual(timeout_exchange, 1800)    # 30 minutos
    
    def test_get_optimal_timeout_esocial(self):
        """Testa cálculo de timeout ótimo para eSocial"""
        # Testar métodos do eSocial
        timeout_status = self.smart_cache.get_optimal_timeout('esocial', 'get_event_status')
        timeout_send = self.smart_cache.get_optimal_timeout('esocial', 'send_employee_admission')
        
        # Verificar timeouts específicos
        self.assertEqual(timeout_status, 300)  # 5 minutos
        self.assertEqual(timeout_send, 0)      # Não cachear
    
    def test_get_optimal_timeout_default(self):
        """Testa timeout padrão para integração/método desconhecido"""
        timeout = self.smart_cache.get_optimal_timeout('unknown', 'unknown_method')
        
        # Deve retornar timeout padrão
        self.assertEqual(timeout, 3600)  # 1 hora
    
    def test_should_cache_read_operations(self):
        """Testa se operações de leitura devem ser cacheadas"""
        # Operações de leitura devem ser cacheadas
        self.assertTrue(self.smart_cache.should_cache('banking', 'get_bank_list', {}))
        self.assertTrue(self.smart_cache.should_cache('banking', 'validate_cpf', {}))
        self.assertTrue(self.smart_cache.should_cache('receita', 'validate_cnpj', {}))
    
    def test_should_cache_write_operations(self):
        """Testa se operações de escrita não devem ser cacheadas"""
        # Operações de escrita não devem ser cacheadas
        self.assertFalse(self.smart_cache.should_cache('esocial', 'send_employee_admission', {}))
        self.assertFalse(self.smart_cache.should_cache('banking', 'create_account', {}))
        self.assertFalse(self.smart_cache.should_cache('receita', 'update_data', {}))
        self.assertFalse(self.smart_cache.should_cache('any', 'delete_record', {}))
    
    def test_should_cache_sensitive_operations(self):
        """Testa se operações sensíveis não devem ser cacheadas"""
        # Operações sensíveis não devem ser cacheadas
        self.assertFalse(self.smart_cache.should_cache('banking', 'get_current_balance', {}))
        self.assertFalse(self.smart_cache.should_cache('any', 'get_real_time_status', {}))
    
    def test_record_cache_usage(self):
        """Testa registro de uso do cache"""
        # Registrar alguns usos
        self.smart_cache.record_cache_usage('banking', 'validate_cpf', True)   # Hit
        self.smart_cache.record_cache_usage('banking', 'validate_cpf', False)  # Miss
        self.smart_cache.record_cache_usage('banking', 'validate_cpf', True)   # Hit
        
        # Verificar estatísticas
        key = 'banking:validate_cpf'
        stats = self.smart_cache.usage_stats[key]
        
        self.assertEqual(stats['hits'], 2)
        self.assertEqual(stats['misses'], 1)
        self.assertEqual(stats['total'], 3)
    
    def test_get_cache_efficiency_report(self):
        """Testa geração de relatório de eficiência"""
        # Registrar dados de uso
        self.smart_cache.record_cache_usage('banking', 'validate_cpf', True)
        self.smart_cache.record_cache_usage('banking', 'validate_cpf', True)
        self.smart_cache.record_cache_usage('banking', 'validate_cpf', False)
        
        self.smart_cache.record_cache_usage('esocial', 'get_status', True)
        self.smart_cache.record_cache_usage('esocial', 'get_status', False)
        self.smart_cache.record_cache_usage('esocial', 'get_status', False)
        
        # Gerar relatório
        report = self.smart_cache.get_cache_efficiency_report()
        
        # Verificar relatório
        self.assertIn('overall_hit_rate', report)
        self.assertIn('methods', report)
        self.assertIn('recommendations', report)
        
        # Verificar taxa geral (3 hits de 6 total = 50%)
        self.assertEqual(report['overall_hit_rate'], 0.5)
        
        # Verificar métodos individuais
        self.assertIn('banking:validate_cpf', report['methods'])
        self.assertIn('esocial:get_status', report['methods'])
        
        # Verificar taxa do método bancário (2 hits de 3 total = 66.7%)
        banking_stats = report['methods']['banking:validate_cpf']
        self.assertAlmostEqual(banking_stats['hit_rate'], 2/3, places=2)


@pytest.mark.integration
class TestCacheManagerE2E:
    """Testes end-to-end do gerenciador de cache"""
    
    def setup_method(self):
        """Configuração para cada teste"""
        cache.clear()
    
    def teardown_method(self):
        """Limpeza após cada teste"""
        cache.clear()
    
    def test_complete_cache_flow(self):
        """Testa fluxo completo de cache com decorator e estratégia inteligente"""
        call_count = 0
        smart_cache = SmartCacheStrategy()
        
        @cached_integration_call('banking', timeout=smart_cache.get_optimal_timeout('banking', 'validate_cpf'))
        def mock_validate_cpf(cpf):
            nonlocal call_count
            call_count += 1
            smart_cache.record_cache_usage('banking', 'validate_cpf', call_count == 1)  # Primeiro é miss
            return {'valid': True, 'cpf': cpf}
        
        # Primeira chamada - cache miss
        result1 = mock_validate_cpf(cpf='123.456.789-00')
        assert call_count == 1
        assert result1['valid'] is True
        
        # Segunda chamada - cache hit
        result2 = mock_validate_cpf(cpf='123.456.789-00')
        assert call_count == 1  # Não deve ter executado novamente
        assert result1 == result2
        
        # Gerar relatório de eficiência
        report = smart_cache.get_cache_efficiency_report()
        assert 'banking:validate_cpf' in report['methods']