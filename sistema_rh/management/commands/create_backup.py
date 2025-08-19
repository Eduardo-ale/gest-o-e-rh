"""
Comando Django para criar backups do sistema.
"""
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from sistema_rh.backup_service import BackupService
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Cria um backup completo do sistema RH'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--no-media',
            action='store_true',
            help='Não incluir arquivos de mídia no backup'
        )
        
        parser.add_argument(
            '--name',
            type=str,
            help='Nome personalizado para o backup'
        )
        
        parser.add_argument(
            '--list',
            action='store_true',
            help='Lista todos os backups disponíveis'
        )
        
        parser.add_argument(
            '--delete',
            type=str,
            help='Remove um backup específico'
        )
        
        parser.add_argument(
            '--info',
            type=str,
            help='Mostra informações detalhadas de um backup'
        )
    
    def handle(self, *args, **options):
        backup_service = BackupService()
        
        try:
            # Listar backups
            if options['list']:
                self.list_backups(backup_service)
                return
            
            # Remover backup
            if options['delete']:
                self.delete_backup(backup_service, options['delete'])
                return
            
            # Informações do backup
            if options['info']:
                self.show_backup_info(backup_service, options['info'])
                return
            
            # Criar backup
            self.create_backup(backup_service, options)
            
        except Exception as e:
            logger.error(f"Erro no comando de backup: {str(e)}")
            raise CommandError(f"Erro ao executar comando: {str(e)}")
    
    def create_backup(self, backup_service: BackupService, options: dict):
        """Cria um novo backup."""
        include_media = not options['no_media']
        
        self.stdout.write("Iniciando criação de backup...")
        self.stdout.write(f"Incluir mídia: {'Sim' if include_media else 'Não'}")
        
        try:
            backup_info = backup_service.create_full_backup(include_media=include_media)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"Backup criado com sucesso!\n"
                    f"Nome: {backup_info['name']}\n"
                    f"Caminho: {backup_info['path']}\n"
                    f"Tamanho: {self.format_size(backup_info['size'])}\n"
                    f"Data: {backup_info['created_at']}"
                )
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"Erro ao criar backup: {str(e)}")
            )
            raise
    
    def list_backups(self, backup_service: BackupService):
        """Lista todos os backups disponíveis."""
        backups = backup_service.list_backups()
        
        if not backups:
            self.stdout.write("Nenhum backup encontrado.")
            return
        
        self.stdout.write(f"Backups disponíveis ({len(backups)}):")
        self.stdout.write("-" * 80)
        
        for backup in backups:
            self.stdout.write(
                f"Nome: {backup['name']}\n"
                f"Tamanho: {self.format_size(backup['size'])}\n"
                f"Data: {backup['created_at']}\n"
                f"Mídia: {'Sim' if backup['includes_media'] else 'Não'}\n"
                f"Registros: {backup['total_records']}\n"
                f"Apps: {', '.join(backup['apps_included'])}\n"
                + "-" * 40
            )
    
    def delete_backup(self, backup_service: BackupService, backup_name: str):
        """Remove um backup específico."""
        if backup_service.delete_backup(backup_name):
            self.stdout.write(
                self.style.SUCCESS(f"Backup '{backup_name}' removido com sucesso.")
            )
        else:
            self.stdout.write(
                self.style.ERROR(f"Erro ao remover backup '{backup_name}'.")
            )
    
    def show_backup_info(self, backup_service: BackupService, backup_name: str):
        """Mostra informações detalhadas de um backup."""
        info = backup_service.get_backup_info(backup_name)
        
        if not info:
            self.stdout.write(
                self.style.ERROR(f"Backup '{backup_name}' não encontrado.")
            )
            return
        
        self.stdout.write(f"Informações do backup: {backup_name}")
        self.stdout.write("-" * 50)
        self.stdout.write(f"Caminho: {info['path']}")
        self.stdout.write(f"Tamanho: {self.format_size(info['size'])}")
        self.stdout.write(f"Arquivos: {info['files_count']}")
        self.stdout.write(f"Banco de dados: {'Sim' if info['has_database'] else 'Não'}")
        self.stdout.write(f"Mídia: {'Sim' if info['has_media'] else 'Não'}")
        self.stdout.write(f"Configurações: {'Sim' if info['has_config'] else 'Não'}")
        
        if info['metadata']:
            metadata = info['metadata']
            self.stdout.write("\nMetadados:")
            self.stdout.write(f"  Versão: {metadata.get('version', 'N/A')}")
            self.stdout.write(f"  Criado em: {metadata.get('created_at', 'N/A')}")
            self.stdout.write(f"  Total de registros: {metadata.get('total_records', 'N/A')}")
            self.stdout.write(f"  Apps incluídos: {', '.join(metadata.get('apps_included', []))}")
    
    def format_size(self, size_bytes: int) -> str:
        """Formata tamanho em bytes para formato legível."""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"