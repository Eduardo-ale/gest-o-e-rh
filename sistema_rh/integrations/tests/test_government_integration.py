"""
Testes de integração para APIs governamentais com mocks
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from django.test import TestCase
from django.core.cache import cache
from sistema_rh.integrations.government_client import (
    eSocialClient, ReceitaFederalClient, GovernmentSyncService
)
from sistema_rh.integrations.exceptions import GovernmentAPIError


class TesteSocialClient(TestCase):
    """Testes para cliente do eSocial"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.client = eSocialClient()
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    @patch('sistema_rh.integrations.government_client.requests.Session.request')
    def test_send_employee_admission_success(self, mock_request):
        """Testa envio bem-sucedido de admissão para eSocial"""
        # Mock da resposta do eSocial
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'status': 'success',
            'receipt_id': 'REC123456789',
            'protocol': 'PROT987654321',
            'errors': [],
            'warnings': []
        }
        mock_response.headers = {'content-type': 'application/json'}
        mock_request.return_value = mock_response
        
        # Dados do funcionário
        employee_data = {
            'cpf': '123.456.789-00',
            'full_name': 'João Silva',
            'gender': 'M',
            'birth_date': '1990-01-15',
            'hire_date': '2024-01-01',
            'employee_code': 'EMP001'
        }
        
        # Executar envio
        result = self.client.send_employee_admission(employee_data)
        
        # Verificar resultado
        self.assertTrue(result['success'])
        self.assertEqual(result['receipt_id'], 'REC123456789')
        self.assertEqual(result['protocol'], 'PROT987654321')
        
        # Verificar se foi feita a requisição correta
        mock_request.assert_called_once()
        args, kwargs = mock_request.call_args
        self.assertEqual(kwargs['method'], 'POST')
        self.assertIn('/eventos', kwargs['url'])
    
    @patch('sistema_rh.integrations.government_client.requests.Session.request')
    def test_send_employee_admission_with_errors(self, mock_request):
        """Testa envio de admissão com erros do eSocial"""
        # Mock da resposta com erros
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'status': 'error',
            'receipt_id': None,
            'protocol': None,
            'errors': ['CPF inválido', 'Data de nascimento obrigatória'],
            'warnings': []
        }
        mock_response.headers = {'content-type': 'application/json'}
        mock_request.return_value = mock_response
        
        # Dados inválidos do funcionário
        employee_data = {
            'cpf': '000.000.000-00',
            'full_name': 'João Silva'
        }
        
        # Executar envio
        result = self.client.send_employee_admission(employee_data)
        
        # Verificar resultado
        self.assertFalse(result['success'])
        self.assertIsNone(result['receipt_id'])
        self.assertEqual(len(result['errors']), 2)
    
    @patch('sistema_rh.integrations.government_client.requests.Session.request')
    def test_send_payroll_data_success(self, mock_request):
        """Testa envio bem-sucedido de folha para eSocial"""
        # Mock da resposta do eSocial
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'status': 'success',
            'receipt_id': 'REC987654321',
            'protocol': 'PROT123456789',
            'errors': [],
            'warnings': ['Valor de adicional noturno baixo']
        }
        mock_response.headers = {'content-type': 'application/json'}
        mock_request.return_value = mock_response
        
        # Dados da folha
        payroll_data = {
            'cpf': '123.456.789-00',
            'period': '2024-01',
            'base_salary': 3000.00,
            'total_amount': 3500.00,
            'category_code': '101'
        }
        
        # Executar envio
        result = self.client.send_payroll_data(payroll_data)
        
        # Verificar resultado
        self.assertTrue(result['success'])
        self.assertEqual(result['receipt_id'], 'REC987654321')
        self.assertEqual(len(result['warnings']), 1)
    
    @patch('sistema_rh.integrations.government_client.requests.Session.request')
    def test_get_event_status_success(self, mock_request):
        """Testa consulta de status de evento"""
        # Mock da resposta de status
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'processed': True,
            'status': 'PROCESSED',
            'errors': [],
            'processing_date': '2024-01-15T14:30:00Z'
        }
        mock_response.headers = {'content-type': 'application/json'}
        mock_request.return_value = mock_response
        
        # Executar consulta
        result = self.client.get_event_status('REC123456789')
        
        # Verificar resultado
        self.assertTrue(result['processed'])
        self.assertEqual(result['status'], 'PROCESSED')
        
        # Verificar se foi feita a requisição correta
        mock_request.assert_called_once()
        args, kwargs = mock_request.call_args
        self.assertEqual(kwargs['method'], 'GET')
        self.assertIn('/consulta/REC123456789', kwargs['url'])
    
    def test_build_s2200_xml(self):
        """Testa construção do XML S-2200"""
        employee_data = {
            'cpf': '123.456.789-00',
            'full_name': 'João Silva',
            'gender': 'M',
            'birth_date': '1990-01-15',
            'hire_date': '2024-01-01',
            'employee_code': 'EMP001'
        }
        
        xml = self.client._build_s2200_xml(employee_data)
        
        # Verificar se XML contém elementos esperados
        self.assertIn('evtAdmissao', xml)
        self.assertIn('123.456.789-00', xml.replace('.', '').replace('-', ''))
        self.assertIn('João Silva', xml)
        self.assertIn('EMP001', xml)
    
    @patch('sistema_rh.integrations.government_client.requests.Session.request')
    def test_api_error_handling(self, mock_request):
        """Testa tratamento de erro da API"""
        # Mock de erro na API
        mock_request.side_effect = Exception("Connection timeout")
        
        # Dados do funcionário
        employee_data = {
            'cpf': '123.456.789-00',
            'full_name': 'João Silva'
        }
        
        # Verificar se exceção é lançada
        with self.assertRaises(GovernmentAPIError):
            self.client.send_employee_admission(employee_data)


class TestReceitaFederalClient(TestCase):
    """Testes para cliente da Receita Federal"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.client = ReceitaFederalClient()
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    @patch('sistema_rh.integrations.government_client.requests.Session.request')
    def test_validate_cpf_success(self, mock_request):
        """Testa validação bem-sucedida de CPF"""
        # Mock da resposta da Receita
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'valid': True,
            'name': 'JOÃO SILVA',
            'birth_date': '1990-01-15',
            'status': 'REGULAR'
        }
        mock_response.headers = {'content-type': 'application/json'}
        mock_request.return_value = mock_response
        
        # Executar validação
        result = self.client.validate_cpf('123.456.789-00')
        
        # Verificar resultado
        self.assertTrue(result['valid'])
        self.assertEqual(result['name'], 'JOÃO SILVA')
        self.assertEqual(result['status'], 'REGULAR')
        
        # Verificar se foi feita a requisição correta
        mock_request.assert_called_once()
        args, kwargs = mock_request.call_args
        self.assertEqual(kwargs['method'], 'GET')
        self.assertIn('/cpf/consulta/12345678900', kwargs['url'])
    
    @patch('sistema_rh.integrations.government_client.requests.Session.request')
    def test_validate_cpf_invalid(self, mock_request):
        """Testa validação de CPF inválido"""
        # Mock da resposta da Receita
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'valid': False,
            'name': '',
            'birth_date': None,
            'status': 'INVALID'
        }
        mock_response.headers = {'content-type': 'application/json'}
        mock_request.return_value = mock_response
        
        # Executar validação
        result = self.client.validate_cpf('000.000.000-00')
        
        # Verificar resultado
        self.assertFalse(result['valid'])
        self.assertEqual(result['status'], 'INVALID')
    
    @patch('sistema_rh.integrations.government_client.requests.Session.request')
    def test_validate_cnpj_success(self, mock_request):
        """Testa validação bem-sucedida de CNPJ"""
        # Mock da resposta da Receita
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'valid': True,
            'company_name': 'EMPRESA TESTE LTDA',
            'trade_name': 'Empresa Teste',
            'status': 'ATIVA',
            'activity_code': '6201-5/00'
        }
        mock_response.headers = {'content-type': 'application/json'}
        mock_request.return_value = mock_response
        
        # Executar validação
        result = self.client.validate_cnpj('12.345.678/0001-90')
        
        # Verificar resultado
        self.assertTrue(result['valid'])
        self.assertEqual(result['company_name'], 'EMPRESA TESTE LTDA')
        self.assertEqual(result['status'], 'ATIVA')
    
    def test_cache_functionality(self):
        """Testa funcionalidade de cache"""
        with patch('sistema_rh.integrations.government_client.requests.Session.request') as mock_request:
            # Mock da resposta da API
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {'valid': True, 'name': 'JOÃO SILVA'}
            mock_response.headers = {'content-type': 'application/json'}
            mock_request.return_value = mock_response
            
            # Primeira chamada - deve fazer requisição
            result1 = self.client.validate_cpf('123.456.789-00')
            self.assertEqual(mock_request.call_count, 1)
            
            # Segunda chamada - deve usar cache
            result2 = self.client.validate_cpf('123.456.789-00')
            self.assertEqual(mock_request.call_count, 1)  # Não deve ter feito nova requisição
            
            # Resultados devem ser iguais
            self.assertEqual(result1, result2)


class TestGovernmentSyncService(TestCase):
    """Testes para serviço de sincronização governamental"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.service = GovernmentSyncService()
        cache.clear()
    
    def tearDown(self):
        """Limpeza após testes"""
        cache.clear()
    
    @patch.object(ReceitaFederalClient, 'validate_cpf')
    @patch.object(eSocialClient, 'send_employee_admission')
    def test_sync_employee_admission_success(self, mock_esocial_send, mock_cpf_validate):
        """Testa sincronização bem-sucedida de admissão"""
        # Mock das validações
        mock_cpf_validate.return_value = {
            'valid': True,
            'name': 'JOÃO SILVA',
            'status': 'REGULAR'
        }
        mock_esocial_send.return_value = {
            'success': True,
            'receipt_id': 'REC123456789',
            'errors': []
        }
        
        # Dados do funcionário
        employee_data = {
            'cpf': '123.456.789-00',
            'full_name': 'João Silva',
            'hire_date': '2024-01-01'
        }
        
        # Executar sincronização
        result = self.service.sync_employee_admission(employee_data)
        
        # Verificar resultado
        self.assertTrue(result['success'])
        self.assertEqual(result['esocial_receipt'], 'REC123456789')
        self.assertTrue(result['cpf_validation']['valid'])
    
    @patch.object(ReceitaFederalClient, 'validate_cpf')
    def test_sync_employee_admission_invalid_cpf(self, mock_cpf_validate):
        """Testa sincronização com CPF inválido"""
        # Mock da validação de CPF inválido
        mock_cpf_validate.return_value = {
            'valid': False,
            'name': '',
            'status': 'INVALID'
        }
        
        # Dados do funcionário
        employee_data = {
            'cpf': '000.000.000-00',
            'full_name': 'João Silva'
        }
        
        # Executar sincronização
        result = self.service.sync_employee_admission(employee_data)
        
        # Verificar resultado
        self.assertFalse(result['success'])
        self.assertEqual(result['error'], 'CPF inválido na Receita Federal')
    
    @patch.object(eSocialClient, 'send_payroll_data')
    def test_sync_payroll_period_success(self, mock_esocial_send):
        """Testa sincronização bem-sucedida de folha"""
        # Mock do envio para eSocial
        mock_esocial_send.return_value = {
            'success': True,
            'receipt_id': 'REC123456789',
            'errors': []
        }
        
        # Dados da folha (múltiplos funcionários)
        payroll_data = [
            {
                'cpf': '123.456.789-00',
                'period': '2024-01',
                'base_salary': 3000.00
            },
            {
                'cpf': '987.654.321-00',
                'period': '2024-01',
                'base_salary': 4000.00
            }
        ]
        
        # Executar sincronização
        result = self.service.sync_payroll_period(payroll_data)
        
        # Verificar resultado
        self.assertTrue(result['success'])
        self.assertEqual(result['total_employees'], 2)
        self.assertEqual(result['successful_sends'], 2)
        self.assertEqual(result['failed_sends'], 0)
        self.assertEqual(len(result['receipts']), 2)
    
    @patch.object(eSocialClient, 'send_payroll_data')
    def test_sync_payroll_period_partial_failure(self, mock_esocial_send):
        """Testa sincronização de folha com falhas parciais"""
        # Mock com sucesso e falha alternados
        mock_esocial_send.side_effect = [
            {'success': True, 'receipt_id': 'REC123456789', 'errors': []},
            {'success': False, 'receipt_id': None, 'errors': ['Dados inválidos']}
        ]
        
        # Dados da folha
        payroll_data = [
            {'cpf': '123.456.789-00', 'period': '2024-01'},
            {'cpf': '000.000.000-00', 'period': '2024-01'}
        ]
        
        # Executar sincronização
        result = self.service.sync_payroll_period(payroll_data)
        
        # Verificar resultado
        self.assertFalse(result['success'])  # Falha geral por ter falhas individuais
        self.assertEqual(result['successful_sends'], 1)
        self.assertEqual(result['failed_sends'], 1)
        self.assertEqual(len(result['errors']), 1)


@pytest.mark.integration
class TestGovernmentIntegrationE2E:
    """Testes end-to-end de integração governamental (com mocks)"""
    
    def setup_method(self):
        """Configuração para cada teste"""
        self.service = GovernmentSyncService()
        cache.clear()
    
    def teardown_method(self):
        """Limpeza após cada teste"""
        cache.clear()
    
    @patch('sistema_rh.integrations.government_client.requests.Session.request')
    def test_complete_employee_admission_flow(self, mock_request):
        """Testa fluxo completo de admissão de funcionário"""
        # Mock das respostas sequenciais
        responses = [
            # Validação de CPF na Receita
            Mock(
                status_code=200,
                json=lambda: {
                    'valid': True,
                    'name': 'JOÃO SILVA',
                    'birth_date': '1990-01-15',
                    'status': 'REGULAR'
                },
                headers={'content-type': 'application/json'}
            ),
            # Envio para eSocial
            Mock(
                status_code=200,
                json=lambda: {
                    'status': 'success',
                    'receipt_id': 'REC123456789',
                    'protocol': 'PROT987654321',
                    'errors': [],
                    'warnings': []
                },
                headers={'content-type': 'application/json'}
            )
        ]
        mock_request.side_effect = responses
        
        # Dados completos do funcionário
        employee_data = {
            'cpf': '123.456.789-00',
            'full_name': 'João Silva',
            'gender': 'M',
            'birth_date': '1990-01-15',
            'hire_date': '2024-01-01',
            'employee_code': 'EMP001',
            'department': 'TI',
            'position': 'Desenvolvedor'
        }
        
        # Executar sincronização completa
        result = self.service.sync_employee_admission(employee_data)
        
        # Verificar resultado
        assert result['success'] is True
        assert result['esocial_receipt'] == 'REC123456789'
        assert result['cpf_validation']['valid'] is True
        assert result['cpf_validation']['name'] == 'JOÃO SILVA'
        assert len(result['errors']) == 0
        
        # Verificar que ambas as chamadas foram feitas
        assert mock_request.call_count == 2
        
        # Verificar URLs das chamadas
        calls = mock_request.call_args_list
        assert '/cpf/consulta/' in calls[0][1]['url']
        assert '/eventos' in calls[1][1]['url']