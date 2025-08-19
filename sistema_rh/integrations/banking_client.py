"""
Cliente para integração com APIs bancárias
"""
import requests
import logging
from typing import Dict, Optional, List
from decimal import Decimal
from django.conf import settings
from django.core.cache import cache
from .base_client import BaseAPIClient
from .exceptions import BankingAPIError, ValidationError

logger = logging.getLogger(__name__)


class BankingAPIClient(BaseAPIClient):
    """Cliente para APIs bancárias"""
    
    def __init__(self):
        super().__init__(
            base_url=getattr(settings, 'BANKING_API_URL', 'https://api.banco.com.br'),
            timeout=30,
            max_retries=3
        )
        self.api_key = getattr(settings, 'BANKING_API_KEY', '')
        
    def get_headers(self) -> Dict[str, str]:
        """Headers padrão para requisições bancárias"""
        return {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'User-Agent': 'SistemaRH/1.0'
        }
    
    def validate_bank_account(self, bank_code: str, agency: str, account: str, 
                            account_type: str = 'corrente') -> Dict:
        """
        Valida dados bancários através da API
        
        Args:
            bank_code: Código do banco (3 dígitos)
            agency: Número da agência
            account: Número da conta
            account_type: Tipo da conta (corrente, poupanca)
            
        Returns:
            Dict com resultado da validação
        """
        cache_key = f"bank_validation_{bank_code}_{agency}_{account}"
        cached_result = cache.get(cache_key)
        
        if cached_result:
            logger.info(f"Validação bancária encontrada no cache: {cache_key}")
            return cached_result
            
        try:
            payload = {
                'bank_code': bank_code,
                'agency': agency,
                'account': account,
                'account_type': account_type
            }
            
            response = self.post('/validate-account', payload)
            
            result = {
                'valid': response.get('valid', False),
                'bank_name': response.get('bank_name', ''),
                'agency_name': response.get('agency_name', ''),
                'account_holder': response.get('account_holder', ''),
                'account_status': response.get('status', ''),
                'validation_date': response.get('validation_date')
            }
            
            # Cache por 24 horas
            cache.set(cache_key, result, 86400)
            
            logger.info(f"Conta bancária validada: {bank_code}-{agency}-{account}")
            return result
            
        except Exception as e:
            logger.error(f"Erro ao validar conta bancária: {str(e)}")
            raise BankingAPIError(f"Falha na validação bancária: {str(e)}")
    
    def get_bank_list(self) -> List[Dict]:
        """
        Obtém lista de bancos disponíveis
        
        Returns:
            Lista de bancos com código e nome
        """
        cache_key = "bank_list"
        cached_banks = cache.get(cache_key)
        
        if cached_banks:
            return cached_banks
            
        try:
            response = self.get('/banks')
            banks = response.get('banks', [])
            
            # Cache por 7 dias
            cache.set(cache_key, banks, 604800)
            
            logger.info(f"Lista de bancos obtida: {len(banks)} bancos")
            return banks
            
        except Exception as e:
            logger.error(f"Erro ao obter lista de bancos: {str(e)}")
            raise BankingAPIError(f"Falha ao obter bancos: {str(e)}")
    
    def validate_pix_key(self, pix_key: str, pix_type: str) -> Dict:
        """
        Valida chave PIX
        
        Args:
            pix_key: Chave PIX
            pix_type: Tipo da chave (cpf, cnpj, email, telefone, aleatoria)
            
        Returns:
            Dict com resultado da validação
        """
        cache_key = f"pix_validation_{pix_type}_{pix_key}"
        cached_result = cache.get(cache_key)
        
        if cached_result:
            return cached_result
            
        try:
            payload = {
                'pix_key': pix_key,
                'pix_type': pix_type
            }
            
            response = self.post('/validate-pix', payload)
            
            result = {
                'valid': response.get('valid', False),
                'holder_name': response.get('holder_name', ''),
                'holder_document': response.get('holder_document', ''),
                'bank_name': response.get('bank_name', ''),
                'validation_date': response.get('validation_date')
            }
            
            # Cache por 1 hora
            cache.set(cache_key, result, 3600)
            
            logger.info(f"Chave PIX validada: {pix_type} - {pix_key}")
            return result
            
        except Exception as e:
            logger.error(f"Erro ao validar PIX: {str(e)}")
            raise BankingAPIError(f"Falha na validação PIX: {str(e)}")
    
    def get_exchange_rates(self, base_currency: str = 'BRL') -> Dict:
        """
        Obtém taxas de câmbio atuais
        
        Args:
            base_currency: Moeda base (padrão BRL)
            
        Returns:
            Dict com taxas de câmbio
        """
        cache_key = f"exchange_rates_{base_currency}"
        cached_rates = cache.get(cache_key)
        
        if cached_rates:
            return cached_rates
            
        try:
            response = self.get(f'/exchange-rates?base={base_currency}')
            rates = response.get('rates', {})
            
            # Cache por 1 hora
            cache.set(cache_key, rates, 3600)
            
            logger.info(f"Taxas de câmbio obtidas para {base_currency}")
            return rates
            
        except Exception as e:
            logger.error(f"Erro ao obter taxas de câmbio: {str(e)}")
            raise BankingAPIError(f"Falha ao obter câmbio: {str(e)}")


class BankingService:
    """Serviço de alto nível para operações bancárias"""
    
    def __init__(self):
        self.client = BankingAPIClient()
    
    def validate_employee_bank_data(self, employee_data: Dict) -> Dict:
        """
        Valida todos os dados bancários de um funcionário
        
        Args:
            employee_data: Dados do funcionário incluindo informações bancárias
            
        Returns:
            Dict com resultado da validação completa
        """
        results = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'validated_data': {}
        }
        
        try:
            # Validar conta bancária principal
            if all(k in employee_data for k in ['bank_code', 'agency', 'account']):
                bank_validation = self.client.validate_bank_account(
                    employee_data['bank_code'],
                    employee_data['agency'],
                    employee_data['account'],
                    employee_data.get('account_type', 'corrente')
                )
                
                results['validated_data']['bank_account'] = bank_validation
                
                if not bank_validation['valid']:
                    results['valid'] = False
                    results['errors'].append('Dados bancários inválidos')
            
            # Validar chave PIX se fornecida
            if 'pix_key' in employee_data and 'pix_type' in employee_data:
                pix_validation = self.client.validate_pix_key(
                    employee_data['pix_key'],
                    employee_data['pix_type']
                )
                
                results['validated_data']['pix'] = pix_validation
                
                if not pix_validation['valid']:
                    results['warnings'].append('Chave PIX inválida')
            
            logger.info(f"Validação bancária completa: {results['valid']}")
            return results
            
        except Exception as e:
            logger.error(f"Erro na validação bancária completa: {str(e)}")
            results['valid'] = False
            results['errors'].append(f"Erro na validação: {str(e)}")
            return results