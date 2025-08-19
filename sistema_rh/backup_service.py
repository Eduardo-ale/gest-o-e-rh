"""
Serviço de backup e restauração de dados do sistema RH.
"""
import json
import os
import zipfile
from datetime import datetime
from typing import Dict, List, Any, Optional
from django.core import serializers
from django.core.management import call_command
from django.db import models
from django.conf import settings
from django.apps import apps
import logging

logger = logging.getLogger(__name__)


class BackupService:
    """Serviço para backup e restauração completa de dados."""
    
    def __init__(self):
        self.backup_dir = getattr(settings, 'BACKUP_DIR', 'backups')
        self.ensure_backup_directory()
    
    def ensure_backup_directory(self):
        """Garante que o diretório de backup existe."""
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir)
    
    def create_full_backup(self, include_media: bool = True) -> Dict[str, Any]:
        """
        Cria um backup completo do sistema.
        
        Args:
            include_media: Se deve incluir arquivos de mídia
            
        Returns:
            Dict com informações do backup criado
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = f'backup_completo_{timestamp}'
        backup_path = os.path.join(self.backup_dir, f'{backup_name}.zip')
        
        logger.info(f"Iniciando backup completo: {backup_name}")
        
        try:
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as backup_zip:
                # 1. Backup dos dados do banco
                db_data = self._export_database_data()
                backup_zip.writestr('database_data.json', json.dumps(db_data, indent=2, default=str))
                
                # 2. Backup dos arquivos de mídia
                if include_media:
                    self._add_media_files_to_backup(backup_zip)
                
                # 3. Backup das configurações
                config_data = self._export_system_configuration()
                backup_zip.writestr('system_config.json', json.dumps(config_data, indent=2))
                
                # 4. Metadados do backup
                metadata = {
                    'created_at': datetime.now().isoformat(),
                    'version': '1.0',
                    'includes_media': include_media,
                    'total_records': sum(len(model_data) for model_data in db_data.values()),
                    'apps_included': list(db_data.keys())
                }
                backup_zip.writestr('metadata.json', json.dumps(metadata, indent=2))
            
            backup_info = {
                'name': backup_name,
                'path': backup_path,
                'size': os.path.getsize(backup_path),
                'created_at': datetime.now(),
                'includes_media': include_media,
                'status': 'completed'
            }
            
            logger.info(f"Backup completo criado com sucesso: {backup_path}")
            return backup_info
            
        except Exception as e:
            logger.error(f"Erro ao criar backup: {str(e)}")
            if os.path.exists(backup_path):
                os.remove(backup_path)
            raise
    
    def _export_database_data(self) -> Dict[str, List[Dict]]:
        """Exporta todos os dados do banco de dados."""
        data = {}
        
        # Apps do sistema RH
        hr_apps = [
            'authentication', 'admissao', 'controle_ponto', 
            'folha_pagamento', 'gestao_ferias', 'relatorios_gerenciais'
        ]
        
        for app_name in hr_apps:
            try:
                app_config = apps.get_app_config(app_name)
                app_data = []
                
                for model in app_config.get_models():
                    model_name = f"{app_name}.{model.__name__}"
                    queryset = model.objects.all()
                    
                    # Serializa os dados do modelo
                    serialized_data = serializers.serialize('python', queryset)
                    
                    # Adiciona informações do modelo
                    for item in serialized_data:
                        item['model_name'] = model_name
                        app_data.append(item)
                
                data[app_name] = app_data
                logger.info(f"Exportados {len(app_data)} registros do app {app_name}")
                
            except Exception as e:
                logger.warning(f"Erro ao exportar app {app_name}: {str(e)}")
                continue
        
        return data
    
    def _add_media_files_to_backup(self, backup_zip: zipfile.ZipFile):
        """Adiciona arquivos de mídia ao backup."""
        media_root = getattr(settings, 'MEDIA_ROOT', 'media')
        
        if os.path.exists(media_root):
            for root, dirs, files in os.walk(media_root):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, media_root)
                    backup_zip.write(file_path, f'media/{arcname}')
    
    def _export_system_configuration(self) -> Dict[str, Any]:
        """Exporta configurações do sistema."""
        return {
            'django_version': getattr(settings, 'DJANGO_VERSION', 'unknown'),
            'installed_apps': getattr(settings, 'INSTALLED_APPS', []),
            'database_engine': settings.DATABASES['default']['ENGINE'],
            'time_zone': getattr(settings, 'TIME_ZONE', 'UTC'),
            'language_code': getattr(settings, 'LANGUAGE_CODE', 'pt-br'),
            'backup_created_at': datetime.now().isoformat()
        }
    
    def list_backups(self) -> List[Dict[str, Any]]:
        """Lista todos os backups disponíveis."""
        backups = []
        
        if not os.path.exists(self.backup_dir):
            return backups
        
        for filename in os.listdir(self.backup_dir):
            if filename.endswith('.zip') and filename.startswith('backup_'):
                file_path = os.path.join(self.backup_dir, filename)
                
                try:
                    # Tenta ler metadados do backup
                    with zipfile.ZipFile(file_path, 'r') as backup_zip:
                        if 'metadata.json' in backup_zip.namelist():
                            metadata_content = backup_zip.read('metadata.json')
                            metadata = json.loads(metadata_content)
                        else:
                            metadata = {}
                    
                    backup_info = {
                        'name': filename.replace('.zip', ''),
                        'filename': filename,
                        'path': file_path,
                        'size': os.path.getsize(file_path),
                        'created_at': metadata.get('created_at', 'unknown'),
                        'includes_media': metadata.get('includes_media', False),
                        'total_records': metadata.get('total_records', 0),
                        'apps_included': metadata.get('apps_included', [])
                    }
                    
                    backups.append(backup_info)
                    
                except Exception as e:
                    logger.warning(f"Erro ao ler backup {filename}: {str(e)}")
                    continue
        
        # Ordena por data de criação (mais recente primeiro)
        backups.sort(key=lambda x: x['created_at'], reverse=True)
        return backups
    
    def delete_backup(self, backup_name: str) -> bool:
        """
        Remove um backup específico.
        
        Args:
            backup_name: Nome do backup (sem extensão)
            
        Returns:
            True se removido com sucesso
        """
        backup_path = os.path.join(self.backup_dir, f'{backup_name}.zip')
        
        try:
            if os.path.exists(backup_path):
                os.remove(backup_path)
                logger.info(f"Backup removido: {backup_name}")
                return True
            else:
                logger.warning(f"Backup não encontrado: {backup_name}")
                return False
                
        except Exception as e:
            logger.error(f"Erro ao remover backup {backup_name}: {str(e)}")
            return False
    
    def get_backup_info(self, backup_name: str) -> Optional[Dict[str, Any]]:
        """
        Obtém informações detalhadas de um backup.
        
        Args:
            backup_name: Nome do backup
            
        Returns:
            Dicionário com informações do backup ou None se não encontrado
        """
        backup_path = os.path.join(self.backup_dir, f'{backup_name}.zip')
        
        if not os.path.exists(backup_path):
            return None
        
        try:
            with zipfile.ZipFile(backup_path, 'r') as backup_zip:
                files_in_backup = backup_zip.namelist()
                
                # Lê metadados se disponível
                metadata = {}
                if 'metadata.json' in files_in_backup:
                    metadata_content = backup_zip.read('metadata.json')
                    metadata = json.loads(metadata_content)
                
                return {
                    'name': backup_name,
                    'path': backup_path,
                    'size': os.path.getsize(backup_path),
                    'files_count': len(files_in_backup),
                    'files_list': files_in_backup,
                    'metadata': metadata,
                    'has_database': 'database_data.json' in files_in_backup,
                    'has_media': any(f.startswith('media/') for f in files_in_backup),
                    'has_config': 'system_config.json' in files_in_backup
                }
                
        except Exception as e:
            logger.error(f"Erro ao ler informações do backup {backup_name}: {str(e)}")
            return None