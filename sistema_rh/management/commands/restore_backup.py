"""
Comando Django para restaurar backup do sistema.
"""
import json
import zipfile
import os
from django.core.management.base import BaseCommand, CommandError
from django.core import serializers
from django.db import transaction
from django.apps import apps
from sistema_rh.backup_service import BackupService
from sistema_rh.data_validator import DataValidator
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Restaura backup do sistema RH'
    
    def add_arguments(self, parser):
        parser.add_argument(
            'backup_name',
            type=str,
            help='Nome do backup para restaurar'
        )
        
        parser.add_argument(
            '--validate-only',
            action='store_true',
            help='Apenas valida o backup sem restaurar'
        )
        
        parser.add_argument(
            '--restore-media',
            action='store_true',
            help='Restaura também arquivos de mídia'
        )
        
        parser.add_argument(
            '--force',
            action='store_true',
            help='Força restauração mesmo com avisos'
        )
        
        parser.add_argument(
            '--apps',
            type=str,
            help='Lista de apps para restaurar (separados por vírgula)'
        )
        
        parser.add_argument(
            '--exclude-apps',
            type=str,
            help='Lista de apps para excluir da restauração'
        )
    
    def handle(self, *args, **options):
        backup_name = options['backup_name']
        
        try:
            backup_service = BackupService()
            
            # Verifica se backup existe
            backup_info = backup_service.get_backup_info(backup_name)
            if not backup_info:
                raise CommandError(f"Backup não encontrado: {backup_name}")
            
            self.stdout.write(f"Preparando restauração do backup: {backup_name}")
            self.stdout.write(f"Tamanho: {self.format_size(backup_info['size'])}")
            self.stdout.write(f"Arquivos: {backup_info['files_count']}")
            
            # Carrega dados do backup
            backup_data = self.load_backup_data(backup_info['path'])
            
            # Valida backup
            validation_result = self.validate_backup(backup_data)
            
            if options['validate_only']:
                self.display_validation_results(validation_result)
                return
            
            if not validation_result['is_valid'] and not options['force']:
                self.stdout.write(
                    self.style.ERROR(
                        "Backup inválido. Use --force para forçar restauração."
                    )
                )
                self.display_validation_results(validation_result)
                return
            
            # Confirma restauração
            if not options['force']:
                confirm = input("Confirma a restauração? Isso substituirá dados existentes (s/N): ")
                if confirm.lower() not in ['s', 'sim', 'y', 'yes']:
                    self.stdout.write("Restauração cancelada.")
                    return
            
            # Executa restauração
            self.execute_restore(backup_data, options)
            
            self.stdout.write(
                self.style.SUCCESS("Backup restaurado com sucesso!")
            )
            
        except Exception as e:
            logger.error(f"Erro na restauração: {str(e)}")
            raise CommandError(f"Erro na restauração: {str(e)}")
    
    def load_backup_data(self, backup_path: str) -> dict:
        """Carrega dados do backup."""
        backup_data = {}
        
        try:
            with zipfile.ZipFile(backup_path, 'r') as backup_zip:
                # Carrega metadados
                if 'metadata.json' in backup_zip.namelist():
                    metadata_content = backup_zip.read('metadata.json')
                    backup_data['metadata'] = json.loads(metadata_content)
                
                # Carrega dados do banco
                if 'database_data.json' in backup_zip.namelist():
                    db_content = backup_zip.read('database_data.json')
                    backup_data['database_data'] = json.loads(db_content)
                
                # Carrega configurações
                if 'system_config.json' in backup_zip.namelist():
                    config_content = backup_zip.read('system_config.json')
                    backup_data['system_config'] = json.loads(config_content)
                
                # Lista arquivos de mídia
                media_files = [f for f in backup_zip.namelist() if f.startswith('media/')]
                backup_data['media_files'] = media_files
                backup_data['backup_zip'] = backup_zip
            
            return backup_data
            
        except Exception as e:
            raise CommandError(f"Erro ao carregar backup: {str(e)}")
    
    def validate_backup(self, backup_data: dict) -> dict:
        """Valida integridade do backup."""
        validator = DataValidator()
        return validator.validate_backup_integrity(backup_data)
    
    def execute_restore(self, backup_data: dict, options: dict):
        """Executa a restauração do backup."""
        self.stdout.write("Iniciando restauração...")
        
        # Filtra apps se especificado
        apps_to_restore = self.get_apps_to_restore(backup_data, options)
        
        # Restaura dados do banco
        if 'database_data' in backup_data:
            self.restore_database_data(backup_data['database_data'], apps_to_restore)
        
        # Restaura arquivos de mídia se solicitado
        if options['restore_media'] and 'media_files' in backup_data:
            self.restore_media_files(backup_data)
        
        self.stdout.write("Restauração concluída.")
    
    def get_apps_to_restore(self, backup_data: dict, options: dict) -> list:
        """Determina quais apps restaurar."""
        all_apps = list(backup_data.get('database_data', {}).keys())
        
        # Apps específicos
        if options['apps']:
            return [app.strip() for app in options['apps'].split(',')]
        
        # Exclui apps específicos
        if options['exclude_apps']:
            excluded = [app.strip() for app in options['exclude_apps'].split(',')]
            return [app for app in all_apps if app not in excluded]
        
        return all_apps
    
    def restore_database_data(self, database_data: dict, apps_to_restore: list):
        """Restaura dados do banco de dados."""
        self.stdout.write("Restaurando dados do banco...")
        
        restored_count = 0
        error_count = 0
        
        with transaction.atomic():
            for app_name in apps_to_restore:
                if app_name not in database_data:
                    self.stdout.write(
                        self.style.WARNING(f"App {app_name} não encontrado no backup")
                    )
                    continue
                
                app_data = database_data[app_name]
                self.stdout.write(f"Restaurando {app_name}: {len(app_data)} registros")
                
                try:
                    # Agrupa por modelo
                    models_data = {}
                    for record in app_data:
                        model_name = record.get('model_name', record.get('model', ''))
                        if model_name not in models_data:
                            models_data[model_name] = []
                        models_data[model_name].append(record)
                    
                    # Restaura cada modelo
                    for model_name, records in models_data.items():
                        try:
                            self.restore_model_data(model_name, records)
                            restored_count += len(records)
                        except Exception as e:
                            error_count += len(records)
                            logger.error(f"Erro ao restaurar {model_name}: {str(e)}")
                            self.stdout.write(
                                self.style.ERROR(f"Erro ao restaurar {model_name}: {str(e)}")
                            )
                
                except Exception as e:
                    error_count += len(app_data)
                    logger.error(f"Erro ao restaurar app {app_name}: {str(e)}")
                    self.stdout.write(
                        self.style.ERROR(f"Erro ao restaurar app {app_name}: {str(e)}")
                    )
        
        self.stdout.write(f"Registros restaurados: {restored_count}")
        if error_count > 0:
            self.stdout.write(
                self.style.WARNING(f"Registros com erro: {error_count}")
            )
    
    def restore_model_data(self, model_name: str, records: list):
        """Restaura dados de um modelo específico."""
        try:
            # Obtém o modelo
            if '.' in model_name:
                app_label, model_class = model_name.split('.', 1)
            else:
                # Tenta extrair do primeiro registro
                if records and 'model' in records[0]:
                    app_label, model_class = records[0]['model'].split('.', 1)
                else:
                    raise ValueError(f"Não foi possível determinar o modelo para {model_name}")
            
            model = apps.get_model(app_label, model_class)
            
            # Limpa dados existentes (cuidado!)
            # Em produção, você pode querer fazer backup antes
            # model.objects.all().delete()
            
            # Restaura registros
            for record in records:
                try:
                    # Prepara dados do registro
                    if 'fields' in record:
                        # Formato de serialização do Django
                        instance_data = record['fields']
                        if 'pk' in record:
                            instance_data['id'] = record['pk']
                    else:
                        # Formato direto
                        instance_data = {k: v for k, v in record.items() 
                                       if k not in ['model', 'model_name']}
                    
                    # Cria ou atualiza registro
                    if 'id' in instance_data:
                        obj, created = model.objects.update_or_create(
                            id=instance_data['id'],
                            defaults=instance_data
                        )
                    else:
                        obj = model.objects.create(**instance_data)
                
                except Exception as e:
                    logger.warning(f"Erro ao restaurar registro de {model_name}: {str(e)}")
                    continue
        
        except Exception as e:
            raise Exception(f"Erro ao restaurar modelo {model_name}: {str(e)}")
    
    def restore_media_files(self, backup_data: dict):
        """Restaura arquivos de mídia."""
        self.stdout.write("Restaurando arquivos de mídia...")
        
        from django.conf import settings
        media_root = getattr(settings, 'MEDIA_ROOT', 'media')
        
        try:
            # Reabre o arquivo ZIP para extrair mídia
            backup_zip = backup_data.get('backup_zip')
            if not backup_zip:
                self.stdout.write(
                    self.style.WARNING("Arquivo ZIP não disponível para restaurar mídia")
                )
                return
            
            media_files = backup_data.get('media_files', [])
            restored_files = 0
            
            for media_file in media_files:
                try:
                    # Remove prefixo 'media/' do caminho
                    relative_path = media_file[6:] if media_file.startswith('media/') else media_file
                    target_path = os.path.join(media_root, relative_path)
                    
                    # Cria diretório se não existir
                    os.makedirs(os.path.dirname(target_path), exist_ok=True)
                    
                    # Extrai arquivo
                    with backup_zip.open(media_file) as source:
                        with open(target_path, 'wb') as target:
                            target.write(source.read())
                    
                    restored_files += 1
                
                except Exception as e:
                    logger.warning(f"Erro ao restaurar arquivo {media_file}: {str(e)}")
                    continue
            
            self.stdout.write(f"Arquivos de mídia restaurados: {restored_files}")
        
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"Erro ao restaurar mídia: {str(e)}")
            )
    
    def display_validation_results(self, validation_result: dict):
        """Exibe resultados da validação."""
        self.stdout.write("\n" + "="*50)
        self.stdout.write("RESULTADO DA VALIDAÇÃO DO BACKUP")
        self.stdout.write("="*50)
        
        if validation_result['is_valid']:
            self.stdout.write(self.style.SUCCESS("✓ Backup válido"))
        else:
            self.stdout.write(self.style.ERROR("✗ Backup inválido"))
        
        stats = validation_result['statistics']
        self.stdout.write(f"Total de apps: {stats['total_apps']}")
        self.stdout.write(f"Total de registros: {stats['total_records']}")
        self.stdout.write(f"Apps com erros: {stats['apps_with_errors']}")
        
        # Exibe erros
        if validation_result['errors']:
            self.stdout.write("\nERROS:")
            self.stdout.write("-" * 30)
            for error in validation_result['errors']:
                self.stdout.write(self.style.ERROR(f"• {error}"))
        
        # Exibe avisos
        if validation_result['warnings']:
            self.stdout.write("\nAVISOS:")
            self.stdout.write("-" * 30)
            for warning in validation_result['warnings']:
                self.stdout.write(self.style.WARNING(f"• {warning}"))
    
    def format_size(self, size_bytes: int) -> str:
        """Formata tamanho em bytes."""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"