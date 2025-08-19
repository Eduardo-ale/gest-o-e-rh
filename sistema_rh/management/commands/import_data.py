"""
Comando Django para importar dados de sistemas legados.
"""
from django.core.management.base import BaseCommand, CommandError
from sistema_rh.import_service import ImportService
from sistema_rh.data_validator import DataValidator
import json
import os
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Importa dados de sistemas legados'
    
    def add_arguments(self, parser):
        parser.add_argument(
            'file_path',
            type=str,
            help='Caminho para o arquivo de dados'
        )
        
        parser.add_argument(
            'model_name',
            type=str,
            help='Nome do modelo Django (formato: app.Model)'
        )
        
        parser.add_argument(
            '--mapping',
            type=str,
            help='Arquivo JSON com mapeamento de campos'
        )
        
        parser.add_argument(
            '--format',
            choices=['csv', 'json', 'excel'],
            default='csv',
            help='Formato do arquivo de dados'
        )
        
        parser.add_argument(
            '--sheet',
            type=str,
            default='0',
            help='Nome ou índice da planilha (para Excel)'
        )
        
        parser.add_argument(
            '--validate-only',
            action='store_true',
            help='Apenas valida os dados sem importar'
        )
        
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Executa importação sem salvar no banco'
        )
        
        parser.add_argument(
            '--report',
            type=str,
            help='Caminho para salvar relatório da importação'
        )
    
    def handle(self, *args, **options):
        file_path = options['file_path']
        model_name = options['model_name']
        
        # Verifica se arquivo existe
        if not os.path.exists(file_path):
            raise CommandError(f"Arquivo não encontrado: {file_path}")
        
        try:
            # Carrega mapeamento de campos
            field_mapping = self.load_field_mapping(options.get('mapping'))
            
            # Inicializa serviços
            import_service = ImportService()
            validator = DataValidator()
            
            self.stdout.write(f"Iniciando importação de {file_path}")
            self.stdout.write(f"Modelo: {model_name}")
            self.stdout.write(f"Formato: {options['format']}")
            
            # Apenas validação
            if options['validate_only']:
                self.validate_data_only(file_path, model_name, field_mapping, options)
                return
            
            # Executa importação
            result = self.execute_import(
                import_service, file_path, model_name, field_mapping, options
            )
            
            # Exibe resultados
            self.display_results(result)
            
            # Salva relatório se solicitado
            if options['report']:
                self.save_report(result, options['report'])
            
        except Exception as e:
            logger.error(f"Erro na importação: {str(e)}")
            raise CommandError(f"Erro na importação: {str(e)}")
    
    def load_field_mapping(self, mapping_file: str) -> dict:
        """Carrega mapeamento de campos."""
        if not mapping_file:
            # Mapeamento padrão (campo origem = campo destino)
            return {}
        
        if not os.path.exists(mapping_file):
            raise CommandError(f"Arquivo de mapeamento não encontrado: {mapping_file}")
        
        try:
            with open(mapping_file, 'r', encoding='utf-8') as f:
                mapping = json.load(f)
            
            self.stdout.write(f"Mapeamento carregado: {len(mapping)} campos")
            return mapping
            
        except json.JSONDecodeError as e:
            raise CommandError(f"Erro no arquivo de mapeamento JSON: {str(e)}")
    
    def validate_data_only(self, file_path: str, model_name: str, 
                          field_mapping: dict, options: dict):
        """Executa apenas validação dos dados."""
        self.stdout.write("Modo validação apenas - dados não serão importados")
        
        # Carrega dados baseado no formato
        data = self.load_data_for_validation(file_path, options['format'], options)
        
        # Executa validação
        validator = DataValidator()
        validation_result = validator.validate_import_data(data, model_name)
        
        # Exibe resultados da validação
        self.display_validation_results(validation_result)
    
    def load_data_for_validation(self, file_path: str, format_type: str, options: dict) -> list:
        """Carrega dados para validação."""
        if format_type == 'csv':
            import pandas as pd
            df = pd.read_csv(file_path, encoding='utf-8')
            return df.to_dict('records')
        
        elif format_type == 'json':
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data if isinstance(data, list) else [data]
        
        elif format_type == 'excel':
            import pandas as pd
            sheet = options.get('sheet', 0)
            try:
                sheet = int(sheet)
            except ValueError:
                pass  # Mantém como string se não for número
            
            df = pd.read_excel(file_path, sheet_name=sheet)
            return df.to_dict('records')
        
        else:
            raise CommandError(f"Formato não suportado: {format_type}")
    
    def execute_import(self, import_service: ImportService, file_path: str,
                      model_name: str, field_mapping: dict, options: dict) -> dict:
        """Executa a importação."""
        format_type = options['format']
        
        if format_type == 'csv':
            return import_service.import_from_csv(file_path, model_name, field_mapping)
        
        elif format_type == 'json':
            return import_service.import_from_json(file_path, model_name, field_mapping)
        
        elif format_type == 'excel':
            sheet = options.get('sheet', 0)
            try:
                sheet = int(sheet)
            except ValueError:
                pass
            
            return import_service.import_from_excel(
                file_path, model_name, field_mapping, sheet
            )
        
        else:
            raise CommandError(f"Formato não suportado: {format_type}")
    
    def display_results(self, result: dict):
        """Exibe resultados da importação."""
        stats = result.get('statistics', {})
        
        self.stdout.write("\n" + "="*50)
        self.stdout.write("RESULTADO DA IMPORTAÇÃO")
        self.stdout.write("="*50)
        
        self.stdout.write(f"Total de registros: {stats.get('total_records', 0)}")
        self.stdout.write(f"Importados com sucesso: {stats.get('successful_imports', 0)}")
        self.stdout.write(f"Falhas na importação: {stats.get('failed_imports', 0)}")
        self.stdout.write(f"Registros ignorados: {stats.get('skipped_records', 0)}")
        
        success_rate = result.get('success_rate', 0)
        if success_rate >= 90:
            style = self.style.SUCCESS
        elif success_rate >= 70:
            style = self.style.WARNING
        else:
            style = self.style.ERROR
        
        self.stdout.write(style(f"Taxa de sucesso: {success_rate:.1f}%"))
        
        # Exibe erros se houver
        if result.get('has_errors'):
            self.stdout.write("\nERROS ENCONTRADOS:")
            self.stdout.write("-" * 30)
            
            for error in result.get('validation_errors', [])[:10]:  # Limita a 10 erros
                self.stdout.write(
                    self.style.ERROR(
                        f"Linha {error['row']}: {error['error']}"
                    )
                )
            
            total_errors = len(result.get('validation_errors', []))
            if total_errors > 10:
                self.stdout.write(f"... e mais {total_errors - 10} erros")
    
    def display_validation_results(self, validation_result: dict):
        """Exibe resultados da validação."""
        self.stdout.write("\n" + "="*50)
        self.stdout.write("RESULTADO DA VALIDAÇÃO")
        self.stdout.write("="*50)
        
        self.stdout.write(f"Total de registros: {validation_result['total_records']}")
        self.stdout.write(f"Registros válidos: {validation_result['valid_records']}")
        self.stdout.write(f"Registros inválidos: {validation_result['invalid_records']}")
        self.stdout.write(f"Taxa de sucesso: {validation_result['success_rate']:.1f}%")
        
        # Exibe erros
        if validation_result['validation_errors']:
            self.stdout.write("\nERROS DE VALIDAÇÃO:")
            self.stdout.write("-" * 30)
            
            for error in validation_result['validation_errors'][:10]:
                self.stdout.write(
                    self.style.ERROR(
                        f"Linha {error['row']}: {error['error']}"
                    )
                )
        
        # Exibe avisos
        if validation_result['validation_warnings']:
            self.stdout.write("\nAVISOS:")
            self.stdout.write("-" * 30)
            
            for warning in validation_result['validation_warnings'][:10]:
                self.stdout.write(
                    self.style.WARNING(
                        f"Linha {warning['row']}: {warning['warning']}"
                    )
                )
    
    def save_report(self, result: dict, report_path: str):
        """Salva relatório da importação."""
        try:
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False, default=str)
            
            self.stdout.write(
                self.style.SUCCESS(f"Relatório salvo em: {report_path}")
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"Erro ao salvar relatório: {str(e)}")
            )