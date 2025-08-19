"""
Validadores para o módulo de admissão
"""
import re
import requests
from typing import Dict, Tuple, Optional, List
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.core.cache import cache
from django.conf import settings
import logging
import hashlib
from datetime import timedelta

logger = logging.getLogger(__name__)


class DocumentValidator:
    """Classe para validação de documentos e dados pessoais com sistema de cache"""
    
    # Configurações de cache
    CACHE_TIMEOUT = getattr(settings, 'VALIDATOR_CACHE_TIMEOUT', 3600)  # 1 hora
    CACHE_PREFIX = 'validator'
    
    def _get_cache_key(self, validation_type: str, value: str) -> str:
        """Gera chave única para cache baseada no tipo de validação e valor"""
        hash_value = hashlib.md5(value.encode()).hexdigest()
        return f"{self.CACHE_PREFIX}:{validation_type}:{hash_value}"
    
    def _get_cached_result(self, validation_type: str, value: str):
        """Recupera resultado do cache se disponível"""
        try:
            cache_key = self._get_cache_key(validation_type, value)
            return cache.get(cache_key)
        except Exception as e:
            logger.warning(f"Erro ao acessar cache: {e}")
            return None
    
    def _set_cached_result(self, validation_type: str, value: str, result, timeout=None):
        """Armazena resultado no cache"""
        try:
            cache_key = self._get_cache_key(validation_type, value)
            timeout = timeout or self.CACHE_TIMEOUT
            cache.set(cache_key, result, timeout)
        except Exception as e:
            logger.warning(f"Erro ao armazenar no cache: {e}")
            # Continua sem cache se houver erro
    
    def validate_cpf(self, cpf: str) -> bool:
        """
        Valida CPF usando algoritmo de dígitos verificadores com cache
        
        Args:
            cpf: CPF no formato XXX.XXX.XXX-XX ou apenas números
            
        Returns:
            bool: True se CPF é válido
        """
        if not cpf:
            return False
            
        # Remove formatação
        cpf_numbers = re.sub(r'[^0-9]', '', cpf)
        
        # Verifica cache primeiro
        cached_result = self._get_cached_result('cpf', cpf_numbers)
        if cached_result is not None:
            return cached_result
        
        # Verifica se tem 11 dígitos
        if len(cpf_numbers) != 11:
            self._set_cached_result('cpf', cpf_numbers, False)
            return False
        
        # Verifica se todos os dígitos são iguais (CPFs inválidos conhecidos)
        if cpf_numbers == cpf_numbers[0] * 11:
            self._set_cached_result('cpf', cpf_numbers, False)
            return False
        
        try:
            # Calcula primeiro dígito verificador
            sum1 = sum(int(cpf_numbers[i]) * (10 - i) for i in range(9))
            digit1 = 11 - (sum1 % 11)
            if digit1 >= 10:
                digit1 = 0
            
            # Calcula segundo dígito verificador
            sum2 = sum(int(cpf_numbers[i]) * (11 - i) for i in range(10))
            digit2 = 11 - (sum2 % 11)
            if digit2 >= 10:
                digit2 = 0
            
            # Verifica se os dígitos calculados conferem
            is_valid = cpf_numbers[9] == str(digit1) and cpf_numbers[10] == str(digit2)
            
            # Armazena no cache
            self._set_cached_result('cpf', cpf_numbers, is_valid)
            return is_valid
            
        except (ValueError, IndexError) as e:
            logger.warning(f"Erro ao validar CPF {cpf}: {e}")
            self._set_cached_result('cpf', cpf_numbers, False)
            return False
    
    def validate_pis(self, pis: str) -> bool:
        """
        Valida PIS usando algoritmo de dígito verificador com cache
        
        Args:
            pis: PIS no formato XXX.XXXXX.XX-X ou apenas números
            
        Returns:
            bool: True se PIS é válido
        """
        if not pis:
            return False
            
        # Remove formatação
        pis_numbers = re.sub(r'[^0-9]', '', pis)
        
        # Verifica cache primeiro
        cached_result = self._get_cached_result('pis', pis_numbers)
        if cached_result is not None:
            return cached_result
        
        # Verifica se tem 11 dígitos
        if len(pis_numbers) != 11:
            self._set_cached_result('pis', pis_numbers, False)
            return False
        
        # Verifica se todos os dígitos são iguais (PIS inválidos conhecidos)
        if pis_numbers == pis_numbers[0] * 11:
            self._set_cached_result('pis', pis_numbers, False)
            return False
        
        try:
            # Sequência de multiplicadores para PIS/PASEP
            multipliers = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
            
            # Calcula dígito verificador
            sum_result = sum(int(pis_numbers[i]) * multipliers[i] for i in range(10))
            remainder = sum_result % 11
            
            if remainder < 2:
                digit = 0
            else:
                digit = 11 - remainder
            
            is_valid = int(pis_numbers[10]) == digit
            
            # Armazena no cache
            self._set_cached_result('pis', pis_numbers, is_valid)
            return is_valid
            
        except (ValueError, IndexError) as e:
            logger.warning(f"Erro ao validar PIS {pis}: {e}")
            self._set_cached_result('pis', pis_numbers, False)
            return False
    
    def validate_bank_account(self, bank_data: Dict) -> Tuple[bool, Optional[str]]:
        """
        Valida dados bancários com verificação via API e cache
        
        Args:
            bank_data: Dicionário com dados bancários
            
        Returns:
            Tuple[bool, Optional[str]]: (é_válido, mensagem_erro)
        """
        if not bank_data:
            return False, "Dados bancários são obrigatórios"
            
        required_fields = ['bank_code', 'agency', 'account', 'account_type']
        
        # Verifica campos obrigatórios
        for field in required_fields:
            if field not in bank_data or not bank_data[field]:
                return False, f"Campo obrigatório ausente: {field}"
        
        # Cria chave única para cache baseada nos dados bancários
        bank_key = f"{bank_data['bank_code']}_{bank_data['agency']}_{bank_data['account']}"
        cached_result = self._get_cached_result('bank_account', bank_key)
        if cached_result is not None:
            return cached_result
        
        try:
            # Valida código do banco (3 dígitos)
            bank_code = str(bank_data['bank_code']).zfill(3)
            if not re.match(r'^\d{3}$', bank_code):
                result = (False, "Código do banco deve ter 3 dígitos")
                self._set_cached_result('bank_account', bank_key, result)
                return result
            
            # Verifica se o banco existe via API do Banco Central
            bank_info = self._validate_bank_code_via_api(bank_code)
            if not bank_info['valid']:
                result = (False, f"Código do banco {bank_code} não encontrado")
                self._set_cached_result('bank_account', bank_key, result)
                return result
            
            # Valida agência
            agency = re.sub(r'[^0-9]', '', str(bank_data['agency']))
            if len(agency) < 3 or len(agency) > 5:
                result = (False, "Agência deve ter entre 3 e 5 dígitos")
                self._set_cached_result('bank_account', bank_key, result)
                return result
            
            # Valida conta
            account = re.sub(r'[^0-9X]', '', str(bank_data['account']).upper())
            if len(account) < 4 or len(account) > 12:
                result = (False, "Conta deve ter entre 4 e 12 caracteres")
                self._set_cached_result('bank_account', bank_key, result)
                return result
            
            # Valida tipo de conta
            valid_account_types = ['corrente', 'poupanca', 'salario']
            if bank_data['account_type'] not in valid_account_types:
                result = (False, f"Tipo de conta deve ser um de: {', '.join(valid_account_types)}")
                self._set_cached_result('bank_account', bank_key, result)
                return result
            
            # Valida dígito verificador da conta se fornecido
            if 'account_digit' in bank_data and bank_data['account_digit']:
                digit_valid = self._validate_account_digit(
                    bank_code, agency, account, str(bank_data['account_digit'])
                )
                if not digit_valid:
                    result = (False, "Dígito verificador da conta inválido")
                    self._set_cached_result('bank_account', bank_key, result)
                    return result
            
            result = (True, None)
            self._set_cached_result('bank_account', bank_key, result)
            return result
            
        except Exception as e:
            logger.error(f"Erro ao validar dados bancários: {e}")
            result = (False, "Erro interno na validação dos dados bancários")
            return result    

    def _validate_bank_code_via_api(self, bank_code: str) -> Dict:
        """
        Valida código do banco via API do Banco Central
        
        Args:
            bank_code: Código do banco (3 dígitos)
            
        Returns:
            Dict: {'valid': bool, 'name': str, 'ispb': str}
        """
        # Verifica cache primeiro
        cached_result = self._get_cached_result('bank_code', bank_code)
        if cached_result is not None:
            return cached_result
        
        try:
            # Lista de bancos principais (fallback se API não estiver disponível)
            known_banks = {
                '001': {'name': 'Banco do Brasil', 'ispb': '00000000'},
                '104': {'name': 'Caixa Econômica Federal', 'ispb': '00360305'},
                '237': {'name': 'Bradesco', 'ispb': '60746948'},
                '341': {'name': 'Itaú', 'ispb': '60701190'},
                '033': {'name': 'Santander', 'ispb': '90400888'},
                '260': {'name': 'Nu Pagamentos', 'ispb': '18236120'},
                '077': {'name': 'Inter', 'ispb': '00416968'},
                '212': {'name': 'Banco Original', 'ispb': '92894922'},
                '290': {'name': 'PagSeguro', 'ispb': '08561701'},
                '323': {'name': 'Mercado Pago', 'ispb': '10573521'},
            }
            
            # Verifica se é um banco conhecido
            if bank_code in known_banks:
                result = {
                    'valid': True,
                    'name': known_banks[bank_code]['name'],
                    'ispb': known_banks[bank_code]['ispb']
                }
                self._set_cached_result('bank_code', bank_code, result, timeout=86400)  # Cache por 24h
                return result
            
            # Tenta consultar API do Banco Central (se disponível)
            try:
                url = f"https://www.bcb.gov.br/pom/spb/estatistica/port/ParticipantesSTRport.csv"
                response = requests.get(url, timeout=10)
                
                if response.status_code == 200:
                    # Processa CSV do Banco Central
                    lines = response.text.split('\n')
                    for line in lines[1:]:  # Pula cabeçalho
                        if line.strip():
                            parts = line.split(',')
                            if len(parts) >= 3 and parts[0].strip().zfill(3) == bank_code:
                                result = {
                                    'valid': True,
                                    'name': parts[1].strip(),
                                    'ispb': parts[2].strip()
                                }
                                self._set_cached_result('bank_code', bank_code, result, timeout=86400)
                                return result
                                
            except requests.RequestException:
                logger.warning(f"Não foi possível consultar API do Banco Central para código {bank_code}")
            
            # Se não encontrou, considera inválido
            result = {'valid': False, 'name': '', 'ispb': ''}
            self._set_cached_result('bank_code', bank_code, result, timeout=3600)  # Cache por 1h
            return result
            
        except Exception as e:
            logger.error(f"Erro ao validar código do banco {bank_code}: {e}")
            return {'valid': False, 'name': '', 'ispb': ''}
    
    def _validate_account_digit(self, bank_code: str, agency: str, account: str, digit: str) -> bool:
        """
        Valida dígito verificador da conta bancária
        
        Args:
            bank_code: Código do banco
            agency: Agência
            account: Conta
            digit: Dígito verificador informado
            
        Returns:
            bool: True se dígito é válido
        """
        # Implementação básica - cada banco tem seu próprio algoritmo
        # Para uma implementação completa, seria necessário implementar
        # o algoritmo específico de cada banco
        
        try:
            # Algoritmo genérico usando módulo 11 (usado por muitos bancos)
            sequence = f"{agency}{account}"
            weights = [2, 3, 4, 5, 6, 7, 8, 9]
            
            total = 0
            weight_index = 0
            
            for i in range(len(sequence) - 1, -1, -1):
                if sequence[i].isdigit():
                    total += int(sequence[i]) * weights[weight_index % len(weights)]
                    weight_index += 1
            
            remainder = total % 11
            calculated_digit = 11 - remainder
            
            if calculated_digit >= 10:
                calculated_digit = 0
            
            return str(calculated_digit) == digit.upper() or digit.upper() == 'X'
            
        except Exception as e:
            logger.warning(f"Erro ao validar dígito da conta: {e}")
            return True  # Em caso de erro, considera válido
    
    def validate_email_format(self, email: str) -> bool:
        """
        Valida formato do email
        
        Args:
            email: Endereço de email
            
        Returns:
            bool: True se email é válido
        """
        try:
            validate_email(email)
            return True
        except ValidationError:
            return False
    
    def validate_phone(self, phone: str) -> bool:
        """
        Valida formato do telefone brasileiro
        
        Args:
            phone: Número de telefone
            
        Returns:
            bool: True se telefone é válido
        """
        # Remove formatação
        phone_numbers = re.sub(r'[^0-9]', '', phone)
        
        # Verifica se tem 10 ou 11 dígitos (com DDD)
        if len(phone_numbers) not in [10, 11]:
            return False
        
        # Verifica se DDD é válido (11 a 99)
        ddd = int(phone_numbers[:2])
        if ddd < 11 or ddd > 99:
            return False
        
        # Para celular (11 dígitos), o terceiro dígito deve ser 9
        if len(phone_numbers) == 11 and phone_numbers[2] != '9':
            return False
        
        return True
    
    def validate_cep(self, cep: str) -> Tuple[bool, Optional[Dict]]:
        """
        Valida CEP e busca informações do endereço
        
        Args:
            cep: CEP no formato XXXXX-XXX ou apenas números
            
        Returns:
            Tuple[bool, Optional[Dict]]: (é_válido, dados_endereco)
        """
        # Remove formatação
        cep_numbers = re.sub(r'[^0-9]', '', cep)
        
        # Verifica se tem 8 dígitos
        if len(cep_numbers) != 8:
            return False, None
        
        try:
            # Consulta API dos Correios (ViaCEP)
            response = requests.get(f'https://viacep.com.br/ws/{cep_numbers}/json/', timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                
                # Verifica se CEP existe
                if 'erro' not in data:
                    return True, {
                        'cep': data.get('cep'),
                        'logradouro': data.get('logradouro'),
                        'bairro': data.get('bairro'),
                        'cidade': data.get('localidade'),
                        'uf': data.get('uf'),
                        'complemento': data.get('complemento', '')
                    }
            
            return False, None
            
        except requests.RequestException as e:
            logger.warning(f"Erro ao validar CEP {cep}: {e}")
            # Em caso de erro na API, considera válido se formato está correto
            return True, None
    
    def validate_birth_date(self, birth_date) -> Tuple[bool, Optional[str]]:
        """
        Valida data de nascimento
        
        Args:
            birth_date: Data de nascimento
            
        Returns:
            Tuple[bool, Optional[str]]: (é_válido, mensagem_erro)
        """
        from datetime import date
        
        today = date.today()
        
        # Verifica se a data não é futura
        if birth_date > today:
            return False, "Data de nascimento não pode ser futura"
        
        # Calcula idade
        age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
        
        # Verifica idade mínima (14 anos para aprendiz)
        if age < 14:
            return False, "Idade mínima é 14 anos"
        
        # Verifica idade máxima (120 anos)
        if age > 120:
            return False, "Idade não pode ser superior a 120 anos"
        
        return True, None
    
    def validate_salary(self, salary: float, position: str = None) -> Tuple[bool, Optional[str]]:
        """
        Valida valor do salário
        
        Args:
            salary: Valor do salário
            position: Cargo (opcional)
            
        Returns:
            Tuple[bool, Optional[str]]: (é_válido, mensagem_erro)
        """
        # Salário mínimo nacional (valor de 2024)
        SALARIO_MINIMO = 1412.00
        
        if salary < SALARIO_MINIMO:
            return False, f"Salário não pode ser inferior ao salário mínimo (R$ {SALARIO_MINIMO:,.2f})"
        
        # Verifica se salário não é excessivamente alto (pode indicar erro)
        if salary > 1000000:  # 1 milhão
            return False, "Salário parece excessivamente alto, verifique o valor"
        
        return True, None
    
    def validate_complete_data(self, employee_data: Dict) -> Tuple[bool, List[str]]:
        """
        Valida todos os dados do colaborador
        
        Args:
            employee_data: Dicionário com todos os dados
            
        Returns:
            Tuple[bool, List[str]]: (é_válido, lista_erros)
        """
        errors = []
        
        # Valida CPF
        if 'cpf' in employee_data:
            if not self.validate_cpf(employee_data['cpf']):
                errors.append("CPF inválido")
        else:
            errors.append("CPF é obrigatório")
        
        # Valida PIS
        if 'pis' in employee_data:
            if not self.validate_pis(employee_data['pis']):
                errors.append("PIS inválido")
        else:
            errors.append("PIS é obrigatório")
        
        # Valida email
        if 'email' in employee_data:
            if not self.validate_email_format(employee_data['email']):
                errors.append("Email inválido")
        else:
            errors.append("Email é obrigatório")
        
        # Valida telefone
        if 'phone' in employee_data:
            if not self.validate_phone(employee_data['phone']):
                errors.append("Telefone inválido")
        else:
            errors.append("Telefone é obrigatório")
        
        # Valida data de nascimento
        if 'birth_date' in employee_data:
            is_valid, error_msg = self.validate_birth_date(employee_data['birth_date'])
            if not is_valid:
                errors.append(error_msg)
        else:
            errors.append("Data de nascimento é obrigatória")
        
        # Valida salário
        if 'base_salary' in employee_data:
            is_valid, error_msg = self.validate_salary(
                float(employee_data['base_salary']), 
                employee_data.get('position')
            )
            if not is_valid:
                errors.append(error_msg)
        else:
            errors.append("Salário base é obrigatório")
        
        # Valida dados bancários
        if 'bank_details' in employee_data:
            is_valid, error_msg = self.validate_bank_account(employee_data['bank_details'])
            if not is_valid:
                errors.append(f"Dados bancários: {error_msg}")
        else:
            errors.append("Dados bancários são obrigatórios")
        
        return len(errors) == 0, errors


class CacheManager:
    """Gerenciador de cache para validações"""
    
    @staticmethod
    def _get_cache_keys(pattern: str):
        """Obtém chaves do cache baseado em padrão"""
        try:
            # Tenta usar o método keys se disponível (Redis)
            if hasattr(cache, 'keys'):
                return cache.keys(pattern)
            else:
                # Para cache em memória, simula a funcionalidade
                # Nota: Esta é uma implementação limitada para testes
                return []
        except Exception as e:
            logger.warning(f"Erro ao obter chaves do cache: {e}")
            return []
    
    @staticmethod
    def clear_validation_cache():
        """Limpa todo o cache de validações"""
        try:
            keys = CacheManager._get_cache_keys('validator:*')
            if keys:
                cache.delete_many(keys)
            else:
                # Fallback: limpa todo o cache se não conseguir obter chaves específicas
                cache.clear()
        except Exception as e:
            logger.warning(f"Erro ao limpar cache de validações: {e}")
    
    @staticmethod
    def clear_cpf_cache():
        """Limpa cache específico de CPF"""
        try:
            keys = CacheManager._get_cache_keys('validator:cpf:*')
            if keys:
                cache.delete_many(keys)
        except Exception as e:
            logger.warning(f"Erro ao limpar cache de CPF: {e}")
    
    @staticmethod
    def clear_pis_cache():
        """Limpa cache específico de PIS"""
        try:
            keys = CacheManager._get_cache_keys('validator:pis:*')
            if keys:
                cache.delete_many(keys)
        except Exception as e:
            logger.warning(f"Erro ao limpar cache de PIS: {e}")
    
    @staticmethod
    def clear_bank_cache():
        """Limpa cache específico de dados bancários"""
        try:
            keys = CacheManager._get_cache_keys('validator:bank_*')
            if keys:
                cache.delete_many(keys)
        except Exception as e:
            logger.warning(f"Erro ao limpar cache bancário: {e}")
    
    @staticmethod
    def get_cache_stats() -> Dict:
        """Retorna estatísticas do cache de validações"""
        try:
            all_keys = CacheManager._get_cache_keys('validator:*')
            cpf_keys = CacheManager._get_cache_keys('validator:cpf:*')
            pis_keys = CacheManager._get_cache_keys('validator:pis:*')
            bank_keys = CacheManager._get_cache_keys('validator:bank_*')
            
            return {
                'total_cached_validations': len(all_keys),
                'cpf_validations': len(cpf_keys),
                'pis_validations': len(pis_keys),
                'bank_validations': len(bank_keys),
            }
        except Exception as e:
            logger.error(f"Erro ao obter estatísticas do cache: {e}")
            return {'error': 'Não foi possível obter estatísticas do cache'}