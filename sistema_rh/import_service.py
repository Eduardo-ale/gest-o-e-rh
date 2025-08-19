"""
Serviço de importação de dados de sistemas legados.
"""
import json
import csv
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, date
from django.db import transaction, models
from django.apps import apps
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
import logging

logger = logging.getLogger(__name__)


class ImportService:
    """Serviço para importação de dados de sistemas legados."""
    
    def __init__(self):
        self.validation_errors = []
        self.import_stats = {
            'total_records': 0,
            'successful_imports': 0,
            'failed_imports': 0,
            'skipped_records': 0
        }
    
    def import_from_csv(self, file_path: str, model_name: str, field_mapping: Dict[str, str]) -> Dict[str, Any]:
        """
        Importa dados de um arquivo CSV.
        
        Args:
            file_path: Caminho para o arquivo CSV
            model_name: Nome do modelo Django (formato: app.Model)
            field_mapping: Mapeamento entre colunas CSV e campos do modelo
            
        Returns:
            Dicionário com estatísticas da importação
        """
        logger.info(f"Iniciando importação CSV: {file_path} -> {model_name}")
        
        try:
            # Carrega o modelo
            model = self._get_model_from_string(model_name)
            if not model:
                raise ValueError(f"Modelo não encontrado: {model_name}")
            
            # Lê o arquivo CSV
            df = pd.read_csv(file_path, encoding='utf-8')
            self.import_stats['total_records'] = len(df)
            
            logger.info(f"Arquivo CSV carregado: {len(df)} registros")
            
            # Processa cada linha
            with transaction.atomic():
                for index, row in df.iterrows():
                    try:
                        self._import_single_record(model, row, field_mapping, index)
                        self.import_stats['successful_imports'] += 1
                        
                    except Exception as e:
                        self.import_stats['failed_imports'] += 1
                        self.validation_errors.append({
                            'row': index + 1,
                            'error': str(e),
                            'data': row.to_dict()
                        })
                        logger.warning(f"Erro na linha {index + 1}: {str(e)}")
            
            return self._generate_import_report()
            
        except Exception as e:
            logger.error(f"Erro na importação CSV: {str(e)}")
            raise
    
    def import_from_json(self, file_path: str, model_name: str, field_mapping: Dict[str, str]) -> Dict[str, Any]:
        """
        Importa dados de um arquivo JSON.
        
        Args:
            file_path: Caminho para o arquivo JSON
            model_name: Nome do modelo Django
            field_mapping: Mapeamento entre chaves JSON e campos do modelo
            
        Returns:
            Dicionário com estatísticas da importação
        """
        logger.info(f"Iniciando importação JSON: {file_path} -> {model_name}")
        
        try:
            # Carrega o modelo
            model = self._get_model_from_string(model_name)
            if not model:
                raise ValueError(f"Modelo não encontrado: {model_name}")
            
            # Lê o arquivo JSON
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Garante que data é uma lista
            if isinstance(data, dict):
                data = [data]
            
            self.import_stats['total_records'] = len(data)
            logger.info(f"Arquivo JSON carregado: {len(data)} registros")
            
            # Processa cada registro
            with transaction.atomic():
                for index, record in enumerate(data):
                    try:
                        # Converte dict para Series para compatibilidade
                        row_series = pd.Series(record)
                        self._import_single_record(model, row_series, field_mapping, index)
                        self.import_stats['successful_imports'] += 1
                        
                    except Exception as e:
                        self.import_stats['failed_imports'] += 1
                        self.validation_errors.append({
                            'row': index + 1,
                            'error': str(e),
                            'data': record
                        })
                        logger.warning(f"Erro no registro {index + 1}: {str(e)}")
            
            return self._generate_import_report()
            
        except Exception as e:
            logger.error(f"Erro na importação JSON: {str(e)}")
            raise
    
    def import_from_excel(self, file_path: str, model_name: str, field_mapping: Dict[str, str], 
                         sheet_name: str = 0) -> Dict[str, Any]:
        """
        Importa dados de um arquivo Excel.
        
        Args:
            file_path: Caminho para o arquivo Excel
            model_name: Nome do modelo Django
            field_mapping: Mapeamento entre colunas e campos do modelo
            sheet_name: Nome ou índice da planilha
            
        Returns:
            Dicionário com estatísticas da importação
        """
        logger.info(f"Iniciando importação Excel: {file_path} -> {model_name}")
        
        try:
            # Carrega o modelo
            model = self._get_model_from_string(model_name)
            if not model:
                raise ValueError(f"Modelo não encontrado: {model_name}")
            
            # Lê o arquivo Excel
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            self.import_stats['total_records'] = len(df)
            
            logger.info(f"Arquivo Excel carregado: {len(df)} registros")
            
            # Processa cada linha
            with transaction.atomic():
                for index, row in df.iterrows():
                    try:
                        self._import_single_record(model, row, field_mapping, index)
                        self.import_stats['successful_imports'] += 1
                        
                    except Exception as e:
                        self.import_stats['failed_imports'] += 1
                        self.validation_errors.append({
                            'row': index + 1,
                            'error': str(e),
                            'data': row.to_dict()
                        })
                        logger.warning(f"Erro na linha {index + 1}: {str(e)}")
            
            return self._generate_import_report()
            
        except Exception as e:
            logger.error(f"Erro na importação Excel: {str(e)}")
            raise
    
    def _import_single_record(self, model: models.Model, row: pd.Series, 
                            field_mapping: Dict[str, str], row_index: int):
        """Importa um único registro."""
        # Prepara os dados do registro
        record_data = {}
        
        for source_field, target_field in field_mapping.items():
            if source_field in row.index:
                value = row[source_field]
                
                # Pula valores nulos/vazios se não obrigatórios
                if pd.isna(value) or value == '':
                    continue
                
                # Converte o valor para o tipo apropriado
                converted_value = self._convert_field_value(model, target_field, value)
                record_data[target_field] = converted_value
        
        # Valida os dados antes de criar
        self._validate_record_data(model, record_data, row_index)
        
        # Cria ou atualiza o registro
        self._create_or_update_record(model, record_data)
    
    def _convert_field_value(self, model: models.Model, field_name: str, value: Any) -> Any:
        """Converte valor para o tipo apropriado do campo."""
        try:
            field = model._meta.get_field(field_name)
            
            # Campo de data
            if isinstance(field, models.DateField):
                if isinstance(value, str):
                    # Tenta diferentes formatos de data
                    for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%Y-%m-%d %H:%M:%S']:
                        try:
                            return datetime.strptime(value, fmt).date()
                        except ValueError:
                            continue
                    raise ValueError(f"Formato de data inválido: {value}")
                elif isinstance(value, datetime):
                    return value.date()
                return value
            
            # Campo de data e hora
            elif isinstance(field, models.DateTimeField):
                if isinstance(value, str):
                    for fmt in ['%Y-%m-%d %H:%M:%S', '%d/%m/%Y %H:%M:%S', '%Y-%m-%d']:
                        try:
                            return datetime.strptime(value, fmt)
                        except ValueError:
                            continue
                    raise ValueError(f"Formato de data/hora inválido: {value}")
                return value
            
            # Campo decimal
            elif isinstance(field, models.DecimalField):
                if isinstance(value, str):
                    # Remove caracteres não numéricos exceto ponto e vírgula
                    value = value.replace(',', '.')
                    value = ''.join(c for c in value if c.isdigit() or c in '.-')
                return float(value) if value else 0
            
            # Campo inteiro
            elif isinstance(field, models.IntegerField):
                if isinstance(value, str):
                    value = ''.join(c for c in value if c.isdigit() or c in '.-')
                return int(float(value)) if value else 0
            
            # Campo booleano
            elif isinstance(field, models.BooleanField):
                if isinstance(value, str):
                    return value.lower() in ['true', '1', 'sim', 'yes', 'verdadeiro']
                return bool(value)
            
            # Campo de texto
            elif isinstance(field, (models.CharField, models.TextField)):
                return str(value).strip() if value else ''
            
            # Outros tipos
            else:
                return value
                
        except Exception as e:
            logger.warning(f"Erro ao converter campo {field_name}: {str(e)}")
            return value
    
    def _validate_record_data(self, model: models.Model, data: Dict[str, Any], row_index: int):
        """Valida os dados do registro."""
        # Validações específicas por modelo
        if model.__name__ == 'Employee':
            self._validate_employee_data(data, row_index)
        elif model.__name__ == 'TimeRecord':
            self._validate_time_record_data(data, row_index)
        # Adicione outras validações conforme necessário
    
    def _validate_employee_data(self, data: Dict[str, Any], row_index: int):
        """Validações específicas para dados de funcionário."""
        # Valida CPF
        if 'cpf' in data:
            cpf = data['cpf']
            if not self._validate_cpf(cpf):
                raise ValidationError(f"CPF inválido: {cpf}")
        
        # Valida PIS
        if 'pis' in data:
            pis = data['pis']
            if not self._validate_pis(pis):
                raise ValidationError(f"PIS inválido: {pis}")
        
        # Valida email
        if 'email' in data:
            email = data['email']
            if email and '@' not in email:
                raise ValidationError(f"Email inválido: {email}")
    
    def _validate_time_record_data(self, data: Dict[str, Any], row_index: int):
        """Validações específicas para registros de ponto."""
        # Valida se o funcionário existe
        if 'employee_id' in data:
            from authentication.models import Employee
            try:
                Employee.objects.get(id=data['employee_id'])
            except Employee.DoesNotExist:
                raise ValidationError(f"Funcionário não encontrado: {data['employee_id']}")
    
    def _validate_cpf(self, cpf: str) -> bool:
        """Valida CPF."""
        # Remove caracteres não numéricos
        cpf = ''.join(filter(str.isdigit, cpf))
        
        if len(cpf) != 11:
            return False
        
        # Verifica se todos os dígitos são iguais
        if cpf == cpf[0] * 11:
            return False
        
        # Calcula os dígitos verificadores
        def calculate_digit(cpf_digits, weights):
            total = sum(int(digit) * weight for digit, weight in zip(cpf_digits, weights))
            remainder = total % 11
            return 0 if remainder < 2 else 11 - remainder
        
        # Primeiro dígito
        first_digit = calculate_digit(cpf[:9], range(10, 1, -1))
        if int(cpf[9]) != first_digit:
            return False
        
        # Segundo dígito
        second_digit = calculate_digit(cpf[:10], range(11, 1, -1))
        if int(cpf[10]) != second_digit:
            return False
        
        return True
    
    def _validate_pis(self, pis: str) -> bool:
        """Valida PIS."""
        # Remove caracteres não numéricos
        pis = ''.join(filter(str.isdigit, pis))
        
        if len(pis) != 11:
            return False
        
        # Pesos para cálculo do dígito verificador
        weights = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        
        # Calcula o dígito verificador
        total = sum(int(digit) * weight for digit, weight in zip(pis[:10], weights))
        remainder = total % 11
        
        if remainder < 2:
            expected_digit = 0
        else:
            expected_digit = 11 - remainder
        
        return int(pis[10]) == expected_digit
    
    def _create_or_update_record(self, model: models.Model, data: Dict[str, Any]):
        """Cria ou atualiza um registro."""
        # Tenta encontrar um registro existente baseado em campos únicos
        unique_fields = self._get_unique_fields(model)
        
        if unique_fields:
            # Constrói filtro baseado em campos únicos
            filter_data = {field: data[field] for field in unique_fields if field in data}
            
            if filter_data:
                try:
                    # Tenta atualizar registro existente
                    instance = model.objects.get(**filter_data)
                    for field, value in data.items():
                        setattr(instance, field, value)
                    instance.save()
                    logger.debug(f"Registro atualizado: {model.__name__} - {filter_data}")
                    return
                except model.DoesNotExist:
                    pass
        
        # Cria novo registro
        instance = model.objects.create(**data)
        logger.debug(f"Registro criado: {model.__name__} - {instance.pk}")
    
    def _get_unique_fields(self, model: models.Model) -> List[str]:
        """Retorna lista de campos únicos do modelo."""
        unique_fields = []
        
        for field in model._meta.get_fields():
            if hasattr(field, 'unique') and field.unique:
                unique_fields.append(field.name)
        
        return unique_fields
    
    def _get_model_from_string(self, model_string: str) -> Optional[models.Model]:
        """Obtém modelo Django a partir de string."""
        try:
            app_label, model_name = model_string.split('.')
            return apps.get_model(app_label, model_name)
        except (ValueError, LookupError) as e:
            logger.error(f"Erro ao obter modelo {model_string}: {str(e)}")
            return None
    
    def _generate_import_report(self) -> Dict[str, Any]:
        """Gera relatório da importação."""
        success_rate = (
            (self.import_stats['successful_imports'] / self.import_stats['total_records']) * 100
            if self.import_stats['total_records'] > 0 else 0
        )
        
        return {
            'timestamp': datetime.now().isoformat(),
            'statistics': self.import_stats,
            'success_rate': round(success_rate, 2),
            'validation_errors': self.validation_errors,
            'has_errors': len(self.validation_errors) > 0
        }
    
    def reset_stats(self):
        """Reseta estatísticas para nova importação."""
        self.validation_errors = []
        self.import_stats = {
            'total_records': 0,
            'successful_imports': 0,
            'failed_imports': 0,
            'skipped_records': 0
        }