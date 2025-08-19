"""
Testes de integração para API bancária com mocks
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from django.test import TestCase
from django.core.cache import cache
from sistema_rh.integrations.banking_client import BankingAPIClient, BankingService
from sistema_rh.integrations.exceptions import BankingAPIError, RetryExhaustedError


class TestBankingAPIClient(TestCase):
    """Testes para cliente da API bancária"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.client = BankingAPIClient()
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    @patch('sistema_rh.integrations.banking_client.requests.Session.request')
    def test_validate_bank_account_success(self, mock_request):
        """Testa validação bem-sucedida de conta bancária"""
        # Mock da resposta da API
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'valid': True,
            'bank_name': 'Banco do Brasil',
            'agency_name': 'Agência Centro',
            'account_holder': 'João Silva',
            'status': 'ACTIVE',
            'validation_date': '2024-01-15T10:30:00Z'
        }
        mock_response.headers = {'content-type': 'application/json'}
        mock_request.return_value = mock_response
        
        # Executar validação
        result = self.client.validate_bank_account('001', '1234', '56789-0')
        
        # Verificar resultado
        self.assertTrue(result['valid'])
        self.assertEqual(result['bank_name'], 'Banco do Brasil')
        self.assertEqual(result['account_holder'], 'João Silva')
        
        # Verificar se foi feita a requisição correta
        mock_request.assert_called_once()
        args, kwargs = mock_request.call_args
        self.assertEqual(kwargs['method'], 'POST')
        self.assertIn('/validate-account', kwargs['url'])
    
    @patch('sistema_rh.integrations.banking_client.requests.Session.request')
    def test_validate_bank_account_invalid(self, mock_request):
        """Testa validação de conta bancária inválida"""
        # Mock da resposta da API
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'valid': False,
            'bank_name': '',
            'agency_name': '',
            'account_holder': '',
            'status': 'INVALID',
            'validation_date': '2024-01-15T10:30:00Z'
        }
        mock_response.headers = {'content-type': 'application/json'}
        mock_request.return_value = mock_response
        
        # Executar validação
        result = self.client.validate_bank_account('999', '0000', '00000-0')
        
        # Verificar resultado
        self.assertFalse(result['valid'])
        self.assertEqual(result['status'], 'INVALID')
    
    @patch('sistema_rh.integrations.banking_client.requests.Session.request')
    def test_validate_bank_account_api_error(self, mock_request):
        """Testa erro na API bancária"""
        # Mock de erro na API
        mock_request.side_effect = Exception("Connection timeout")
        
        # Verificar se exceção é lançada
        with self.assertRaises(BankingAPIError):
            self.client.validate_bank_account('001', '1234', '56789-0')
    
    @patch('sistema_rh.integrations.banking_client.requests.Session.request')
    def test_get_bank_list_success(self, mock_request):
        """Testa obtenção da lista de bancos"""
        # Mock da resposta da API
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'banks': [
                {'code': '001', 'name': 'Banco do Brasil'},
                {'code': '104', 'name': 'Caixa Econômica Federal'},
                {'code': '237', 'name': 'Bradesco'}
            ]
        }
        mock_response.headers = {'content-type': 'application/json'}
        mock_request.return_value = mock_response
        
        # Executar obtenção da lista
        banks = self.client.get_bank_list()
        
        # Verificar resultado
        self.assertEqual(len(banks), 3)
        self.assertEqual(banks[0]['code'], '001')
        self.assertEqual(banks[0]['name'], 'Banco do Brasil')
    
    @patch('sistema_rh.integrations.banking_client.requests.Session.request')
    def test_validate_pix_key_success(self, mock_request):
        """Testa validação bem-sucedida de chave PIX"""
        # Mock da resposta da API
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'valid': True,
            'holder_name': 'Maria Santos',
            'holder_document': '123.456.789-00',
            'bank_name': 'Itaú',
            'validation_date': '2024-01-15T10:30:00Z'
        }
        mock_response.headers = {'content-type': 'application/json'}
        mock_request.return_value = mock_response
        
        # Executar validação
        result = self.client.validate_pix_key('123.456.789-00', 'cpf')
        
        # Verificar resultado
        self.assertTrue(result['valid'])
        self.assertEqual(result['holder_name'], 'Maria Santos')
        self.assertEqual(result['bank_name'], 'Itaú')
    
    def test_cache_functionality(self):
        """Testa funcionalidade de cache"""
        with patch('sistema_rh.integrations.banking_client.requests.Session.request') as mock_request:
            # Mock da resposta da API
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {'valid': True, 'bank_name': 'Teste'}
            mock_response.headers = {'content-type': 'application/json'}
            mock_request.return_value = mock_response
            
            # Primeira chamada - deve fazer requisição
            result1 = self.client.validate_bank_account('001', '1234', '56789-0')
            self.assertEqual(mock_request.call_count, 1)
            
            # Segunda chamada - deve usar cache
            result2 = self.client.validate_bank_account('001', '1234', '56789-0')
            self.assertEqual(mock_request.call_count, 1)  # Não deve ter feito nova requisição
            
            # Resultados devem ser iguais
            self.assertEqual(result1, result2)


class TestBankingService(TestCase):
    """Testes para serviço bancário de alto nível"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.service = BankingService()
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    @patch.object(BankingAPIClient, 'validate_bank_account')
    @patch.object(BankingAPIClient, 'validate_pix_key')
    def test_validate_employee_bank_data_success(self, mock_validate_pix, mock_validate_account):
        """Testa validação completa bem-sucedida de dados bancários"""
        # Mock das validações
        mock_validate_account.return_value = {
            'valid': True,
            'bank_name': 'Banco do Brasil',
            'account_holder': 'João Silva'
        }
        mock_validate_pix.return_value = {
            'valid': True,
            'holder_name': 'João Silva',
            'bank_name': 'Banco do Brasil'
        }
        
        # Dados do funcionário
        employee_data = {
            'bank_code': '001',
            'agency': '1234',
            'account': '56789-0',
            'account_type': 'corrente',
            'pix_key': '123.456.789-00',
            'pix_type': 'cpf'
        }
        
        # Executar validação
        result = self.service.validate_employee_bank_data(employee_data)
        
        # Verificar resultado
        self.assertTrue(result['valid'])
        self.assertEqual(len(result['errors']), 0)
        self.assertIn('bank_account', result['validated_data'])
        self.assertIn('pix', result['validated_data'])
    
    @patch.object(BankingAPIClient, 'validate_bank_account')
    def test_validate_employee_bank_data_invalid_account(self, mock_validate_account):
        """Testa validação com conta bancária inválida"""
        # Mock da validação
        mock_validate_account.return_value = {
            'valid': False,
            'bank_name': '',
            'account_holder': ''
        }
        
        # Dados do funcionário
        employee_data = {
            'bank_code': '999',
            'agency': '0000',
            'account': '00000-0',
            'account_type': 'corrente'
        }
        
        # Executar validação
        result = self.service.validate_employee_bank_data(employee_data)
        
        # Verificar resultado
        self.assertFalse(result['valid'])
        self.assertIn('Dados bancários inválidos', result['errors'])
    
    @patch.object(BankingAPIClient, 'validate_bank_account')
    @patch.object(BankingAPIClient, 'validate_pix_key')
    def test_validate_employee_bank_data_with_warnings(self, mock_validate_pix, mock_validate_account):
        """Testa validação com warnings (PIX inválido mas conta válida)"""
        # Mock das validações
        mock_validate_account.return_value = {
            'valid': True,
            'bank_name': 'Banco do Brasil',
            'account_holder': 'João Silva'
        }
        mock_validate_pix.return_value = {
            'valid': False,
            'holder_name': '',
            'bank_name': ''
        }
        
        # Dados do funcionário
        employee_data = {
            'bank_code': '001',
            'agency': '1234',
            'account': '56789-0',
            'pix_key': 'chave-invalida',
            'pix_type': 'aleatoria'
        }
        
        # Executar validação
        result = self.service.validate_employee_bank_data(employee_data)
        
        # Verificar resultado
        self.assertTrue(result['valid'])  # Conta válida, então resultado geral é válido
        self.assertIn('Chave PIX inválida', result['warnings'])
    
    @patch.object(BankingAPIClient, 'validate_bank_account')
    def test_validate_employee_bank_data_exception(self, mock_validate_account):
        """Testa tratamento de exceção durante validação"""
        # Mock de exceção
        mock_validate_account.side_effect = BankingAPIError("API indisponível")
        
        # Dados do funcionário
        employee_data = {
            'bank_code': '001',
            'agency': '1234',
            'account': '56789-0'
        }
        
        # Executar validação
        result = self.service.validate_employee_bank_data(employee_data)
        
        # Verificar resultado
        self.assertFalse(result['valid'])
        self.assertTrue(any('Erro na validação' in error for error in result['errors']))


class TestBankingIntegrationRetry(TestCase):
    """Testes para sistema de retry da integração bancária"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.client = BankingAPIClient()
        cache.clear()
    
    @patch('sistema_rh.integrations.banking_client.requests.Session.request')
    def test_retry_on_server_error(self, mock_request):
        """Testa retry em caso de erro do servidor"""
        # Mock de erro seguido de sucesso
        mock_response_error = Mock()
        mock_response_error.status_code = 500
        mock_response_error.text = "Internal Server Error"
        
        mock_response_success = Mock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {'valid': True}
        mock_response_success.headers = {'content-type': 'application/json'}
        
        mock_request.side_effect = [mock_response_error, mock_response_success]
        
        # Executar validação
        result = self.client.validate_bank_account('001', '1234', '56789-0')
        
        # Verificar que houve retry e sucesso
        self.assertTrue(result['valid'])
        self.assertEqual(mock_request.call_count, 2)
    
    @patch('sistema_rh.integrations.banking_client.requests.Session.request')
    def test_retry_exhausted(self, mock_request):
        """Testa esgotamento de tentativas de retry"""
        # Mock de erro persistente
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_request.return_value = mock_response
        
        # Verificar se exceção é lançada após esgotar tentativas
        with self.assertRaises(BankingAPIError):
            self.client.validate_bank_account('001', '1234', '56789-0')
        
        # Verificar número de tentativas
        self.assertEqual(mock_request.call_count, self.client.max_retries + 1)


@pytest.mark.integration
class TestBankingIntegrationE2E:
    """Testes end-to-end de integração bancária (com mocks)"""
    
    def setup_method(self):
        """Configuração para cada teste"""
        self.service = BankingService()
        cache.clear()
    
    def teardown_method(self):
        """Limpeza após cada teste"""
        cache.clear()
    
    @patch('sistema_rh.integrations.banking_client.requests.Session.request')
    def test_complete_employee_validation_flow(self, mock_request):
        """Testa fluxo completo de validação de funcionário"""
        # Mock das respostas sequenciais
        responses = [
            # Validação de conta bancária
            Mock(
                status_code=200,
                json=lambda: {
                    'valid': True,
                    'bank_name': 'Banco do Brasil',
                    'account_holder': 'João Silva',
                    'status': 'ACTIVE'
                },
                headers={'content-type': 'application/json'}
            ),
            # Validação de PIX
            Mock(
                status_code=200,
                json=lambda: {
                    'valid': True,
                    'holder_name': 'João Silva',
                    'bank_name': 'Banco do Brasil'
                },
                headers={'content-type': 'application/json'}
            )
        ]
        mock_request.side_effect = responses
        
        # Dados completos do funcionário
        employee_data = {
            'name': 'João Silva',
            'cpf': '123.456.789-00',
            'bank_code': '001',
            'agency': '1234',
            'account': '56789-0',
            'account_type': 'corrente',
            'pix_key': '123.456.789-00',
            'pix_type': 'cpf'
        }
        
        # Executar validação completa
        result = self.service.validate_employee_bank_data(employee_data)
        
        # Verificar resultado
        assert result['valid'] is True
        assert len(result['errors']) == 0
        assert 'bank_account' in result['validated_data']
        assert 'pix' in result['validated_data']
        assert result['validated_data']['bank_account']['valid'] is True
        assert result['validated_data']['pix']['valid'] is True
        
        # Verificar que ambas as validações foram chamadas
        assert mock_request.call_count == 2