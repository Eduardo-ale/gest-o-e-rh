"""
Validador de dados para importação e backup/restore.
"""
import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, date
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import models
import logging

logger = logging.getLogger(__name__)


class DataValidator:
    """Validador de dados para importação e operações de backup."""
    
    def __init__(self):
        self.validation_errors = []
        self.validation_warnings = []
    
    def validate_import_data(self, data: List[Dict[str, Any]], model_name: str) -> Dict[str, Any]:
        """
        Valida dados antes da importação.
        
        Args:
            data: Lista de registros para validar
            model_name: Nome do modelo Django
            
        Returns:
            Dicionário com resultado da validação
        """
        logger.info(f"Iniciando validação de {len(data)} registros para {model_name}")
        
        self.validation_errors = []
        self.validation_warnings = []
        
        valid_records = []
        invalid_records = []
        
        for index, record in enumerate(data):
            try:
                # Validação geral
                self._validate_record_structure(record, index)
                
                # Validação específica por modelo
                if model_name == 'authentication.Employee':
                    self._validate_employee_record(record, index)
                elif model_name == 'controle_ponto.TimeRecord':
                    self._validate_time_record(record, index)
                elif model_name == 'folha_pagamento.PayrollCalculation':
                    self._validate_payroll_record(record, index)
                elif model_name == 'gestao_ferias.VacationRequest':
                    self._validate_vacation_record(record, index)
                
                valid_records.append(record)
                
            except ValidationError as e:
                invalid_records.append({
                    'index': index,
                    'record': record,
                    'errors': str(e)
                })
                self.validation_errors.append({
                    'row': index + 1,
                    'error': str(e),
                    'data': record
                })
        
        return {
            'total_records': len(data),
            'valid_records': len(valid_records),
            'invalid_records': len(invalid_records),
            'validation_errors': self.validation_errors,
            'validation_warnings': self.validation_warnings,
            'valid_data': valid_records,
            'invalid_data': invalid_records,
            'success_rate': (len(valid_records) / len(data)) * 100 if data else 0
        }
    
    def _validate_record_structure(self, record: Dict[str, Any], index: int):
        """Valida estrutura básica do registro."""
        if not isinstance(record, dict):
            raise ValidationError(f"Registro deve ser um dicionário")
        
        if not record:
            raise ValidationError(f"Registro não pode estar vazio")
    
    def _validate_employee_record(self, record: Dict[str, Any], index: int):
        """Valida registro de funcionário."""
        required_fields = ['full_name', 'cpf']
        
        # Verifica campos obrigatórios
        for field in required_fields:
            if field not in record or not record[field]:
                raise ValidationError(f"Campo obrigatório ausente: {field}")
        
        # Valida CPF
        if 'cpf' in record:
            if not self.validate_cpf(record['cpf']):
                raise ValidationError(f"CPF inválido: {record['cpf']}")
        
        # Valida PIS se presente
        if 'pis' in record and record['pis']:
            if not self.validate_pis(record['pis']):
                raise ValidationError(f"PIS inválido: {record['pis']}")
        
        # Valida email se presente
        if 'email' in record and record['email']:
            try:
                validate_email(record['email'])
            except ValidationError:
                raise ValidationError(f"Email inválido: {record['email']}")
        
        # Valida data de nascimento
        if 'birth_date' in record and record['birth_date']:
            birth_date = self._parse_date(record['birth_date'])
            if birth_date and birth_date > date.today():
                raise ValidationError("Data de nascimento não pode ser futura")
        
        # Valida data de contratação
        if 'hire_date' in record and record['hire_date']:
            hire_date = self._parse_date(record['hire_date'])
            if hire_date and hire_date > date.today():
                self.validation_warnings.append({
                    'row': index + 1,
                    'warning': 'Data de contratação é futura',
                    'field': 'hire_date',
                    'value': record['hire_date']
                })
        
        # Valida salário
        if 'base_salary' in record and record['base_salary']:
            try:
                salary = float(record['base_salary'])
                if salary < 0:
                    raise ValidationError("Salário não pode ser negativo")
                if salary > 1000000:  # Limite razoável
                    self.validation_warnings.append({
                        'row': index + 1,
                        'warning': 'Salário muito alto, verifique se está correto',
                        'field': 'base_salary',
                        'value': record['base_salary']
                    })
            except (ValueError, TypeError):
                raise ValidationError(f"Salário inválido: {record['base_salary']}")
        
        # Valida dados bancários se presentes
        if 'bank_details' in record and record['bank_details']:
            self._validate_bank_details(record['bank_details'], index)
    
    def _validate_time_record(self, record: Dict[str, Any], index: int):
        """Valida registro de ponto."""
        required_fields = ['employee_id', 'timestamp', 'record_type']
        
        # Verifica campos obrigatórios
        for field in required_fields:
            if field not in record or record[field] is None:
                raise ValidationError(f"Campo obrigatório ausente: {field}")
        
        # Valida tipo de registro
        valid_types = ['entrada', 'saida', 'inicio_intervalo', 'fim_intervalo']
        if record['record_type'] not in valid_types:
            raise ValidationError(f"Tipo de registro inválido: {record['record_type']}")
        
        # Valida timestamp
        if 'timestamp' in record:
            timestamp = self._parse_datetime(record['timestamp'])
            if timestamp and timestamp > datetime.now():
                raise ValidationError("Timestamp não pode ser futuro")
    
    def _validate_payroll_record(self, record: Dict[str, Any], index: int):
        """Valida registro de folha de pagamento."""
        required_fields = ['employee_id', 'period_id', 'base_amount']
        
        # Verifica campos obrigatórios
        for field in required_fields:
            if field not in record or record[field] is None:
                raise ValidationError(f"Campo obrigatório ausente: {field}")
        
        # Valida valores monetários
        monetary_fields = ['base_amount', 'overtime_amount', 'bonus_amount', 'deductions', 'net_amount']
        for field in monetary_fields:
            if field in record and record[field] is not None:
                try:
                    value = float(record[field])
                    if field in ['base_amount', 'net_amount'] and value < 0:
                        raise ValidationError(f"{field} não pode ser negativo")
                except (ValueError, TypeError):
                    raise ValidationError(f"Valor monetário inválido em {field}: {record[field]}")
    
    def _validate_vacation_record(self, record: Dict[str, Any], index: int):
        """Valida registro de férias."""
        required_fields = ['employee_id', 'start_date', 'end_date', 'days_requested']
        
        # Verifica campos obrigatórios
        for field in required_fields:
            if field not in record or record[field] is None:
                raise ValidationError(f"Campo obrigatório ausente: {field}")
        
        # Valida datas
        start_date = self._parse_date(record['start_date'])
        end_date = self._parse_date(record['end_date'])
        
        if start_date and end_date:
            if start_date >= end_date:
                raise ValidationError("Data de início deve ser anterior à data de fim")
            
            # Calcula dias e compara com dias solicitados
            calculated_days = (end_date - start_date).days + 1
            requested_days = int(record['days_requested'])
            
            if abs(calculated_days - requested_days) > 1:  # Tolerância de 1 dia
                self.validation_warnings.append({
                    'row': index + 1,
                    'warning': f'Dias calculados ({calculated_days}) diferem dos solicitados ({requested_days})',
                    'field': 'days_requested'
                })
        
        # Valida status se presente
        if 'status' in record and record['status']:
            valid_statuses = ['pendente', 'aprovado', 'rejeitado', 'cancelado']
            if record['status'] not in valid_statuses:
                raise ValidationError(f"Status inválido: {record['status']}")
    
    def _validate_bank_details(self, bank_details: Any, index: int):
        """Valida dados bancários."""
        if isinstance(bank_details, str):
            try:
                import json
                bank_details = json.loads(bank_details)
            except json.JSONDecodeError:
                raise ValidationError("Dados bancários devem estar em formato JSON válido")
        
        if not isinstance(bank_details, dict):
            raise ValidationError("Dados bancários devem ser um objeto JSON")
        
        # Valida campos obrigatórios
        required_bank_fields = ['banco', 'agencia', 'conta']
        for field in required_bank_fields:
            if field not in bank_details or not bank_details[field]:
                raise ValidationError(f"Campo bancário obrigatório ausente: {field}")
        
        # Valida formato da agência
        agencia = str(bank_details['agencia']).replace('-', '').replace('.', '')
        if not agencia.isdigit() or len(agencia) < 3:
            raise ValidationError(f"Formato de agência inválido: {bank_details['agencia']}")
        
        # Valida formato da conta
        conta = str(bank_details['conta']).replace('-', '').replace('.', '')
        if not re.match(r'^\d+$', conta.replace('-', '')) or len(conta) < 4:
            raise ValidationError(f"Formato de conta inválido: {bank_details['conta']}")
    
    def validate_cpf(self, cpf: str) -> bool:
        """Valida CPF."""
        if not cpf:
            return False
        
        # Converte para string se necessário
        cpf = str(cpf)
        
        # Remove caracteres não numéricos
        cpf = re.sub(r'[^0-9]', '', cpf)
        
        if len(cpf) != 11:
            return False
        
        # Verifica se todos os dígitos são iguais
        if cpf == cpf[0] * 11:
            return False
        
        # Calcula primeiro dígito verificador
        sum1 = sum(int(cpf[i]) * (10 - i) for i in range(9))
        digit1 = 11 - (sum1 % 11)
        if digit1 >= 10:
            digit1 = 0
        
        if int(cpf[9]) != digit1:
            return False
        
        # Calcula segundo dígito verificador
        sum2 = sum(int(cpf[i]) * (11 - i) for i in range(10))
        digit2 = 11 - (sum2 % 11)
        if digit2 >= 10:
            digit2 = 0
        
        if int(cpf[10]) != digit2:
            return False
        
        return True
    
    def validate_pis(self, pis: str) -> bool:
        """Valida PIS."""
        if not pis:
            return False
        
        # Converte para string se necessário
        pis = str(pis)
        
        # Remove caracteres não numéricos
        pis = re.sub(r'[^0-9]', '', pis)
        
        if len(pis) != 11:
            return False
        
        # Pesos para cálculo
        weights = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        
        # Calcula dígito verificador
        sum_total = sum(int(pis[i]) * weights[i] for i in range(10))
        remainder = sum_total % 11
        
        if remainder < 2:
            expected_digit = 0
        else:
            expected_digit = 11 - remainder
        
        return int(pis[10]) == expected_digit
    
    def _parse_date(self, date_value: Any) -> Optional[date]:
        """Converte valor para data."""
        if not date_value:
            return None
        
        if isinstance(date_value, date):
            return date_value
        
        if isinstance(date_value, datetime):
            return date_value.date()
        
        if isinstance(date_value, str):
            # Tenta diferentes formatos
            formats = ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%Y-%m-%d %H:%M:%S']
            for fmt in formats:
                try:
                    return datetime.strptime(date_value, fmt).date()
                except ValueError:
                    continue
        
        return None
    
    def _parse_datetime(self, datetime_value: Any) -> Optional[datetime]:
        """Converte valor para datetime."""
        if not datetime_value:
            return None
        
        if isinstance(datetime_value, datetime):
            return datetime_value
        
        if isinstance(datetime_value, str):
            # Tenta diferentes formatos
            formats = ['%Y-%m-%d %H:%M:%S', '%d/%m/%Y %H:%M:%S', '%Y-%m-%d']
            for fmt in formats:
                try:
                    return datetime.strptime(datetime_value, fmt)
                except ValueError:
                    continue
        
        return None
    
    def validate_backup_integrity(self, backup_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Valida integridade de dados de backup.
        
        Args:
            backup_data: Dados do backup para validar
            
        Returns:
            Resultado da validação
        """
        logger.info("Validando integridade do backup")
        
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'statistics': {
                'total_apps': 0,
                'total_records': 0,
                'apps_with_errors': 0
            }
        }
        
        try:
            # Verifica estrutura básica
            if 'metadata' not in backup_data:
                validation_result['errors'].append("Metadados do backup ausentes")
                validation_result['is_valid'] = False
            
            if 'database_data' not in backup_data:
                validation_result['errors'].append("Dados do banco ausentes")
                validation_result['is_valid'] = False
            
            # Valida metadados
            if 'metadata' in backup_data:
                metadata = backup_data['metadata']
                required_metadata = ['created_at', 'version', 'apps_included']
                
                for field in required_metadata:
                    if field not in metadata:
                        validation_result['warnings'].append(f"Metadado ausente: {field}")
            
            # Valida dados do banco
            if 'database_data' in backup_data:
                db_data = backup_data['database_data']
                validation_result['statistics']['total_apps'] = len(db_data)
                
                for app_name, app_data in db_data.items():
                    try:
                        # Valida estrutura dos dados do app
                        if not isinstance(app_data, list):
                            validation_result['errors'].append(f"Dados do app {app_name} devem ser uma lista")
                            validation_result['statistics']['apps_with_errors'] += 1
                            continue
                        
                        validation_result['statistics']['total_records'] += len(app_data)
                        
                        # Valida alguns registros de amostra
                        sample_size = min(10, len(app_data))
                        for i in range(sample_size):
                            record = app_data[i]
                            if not isinstance(record, dict):
                                validation_result['errors'].append(
                                    f"Registro inválido no app {app_name}, índice {i}"
                                )
                                validation_result['statistics']['apps_with_errors'] += 1
                                break
                            
                            if 'model' not in record or 'fields' not in record:
                                validation_result['errors'].append(
                                    f"Estrutura de registro inválida no app {app_name}, índice {i}"
                                )
                                validation_result['statistics']['apps_with_errors'] += 1
                                break
                    
                    except Exception as e:
                        validation_result['errors'].append(f"Erro ao validar app {app_name}: {str(e)}")
                        validation_result['statistics']['apps_with_errors'] += 1
            
            # Define se o backup é válido
            validation_result['is_valid'] = len(validation_result['errors']) == 0
            
            logger.info(f"Validação de backup concluída: {'Válido' if validation_result['is_valid'] else 'Inválido'}")
            
        except Exception as e:
            logger.error(f"Erro na validação de backup: {str(e)}")
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Erro interno na validação: {str(e)}")
        
        return validation_result