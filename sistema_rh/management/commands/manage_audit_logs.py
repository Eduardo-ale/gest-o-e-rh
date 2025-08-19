"""
Comando para gerenciar retenção e arquivamento de logs de auditoria.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
import os
import gzip
import json
import logging
from sistema_rh.models import AuditLog, SecurityAlert


class Command(BaseCommand):
    help = 'Gerencia retenção e arquivamento de logs de auditoria'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--action',
            type=str,
            choices=['archive', 'cleanup', 'both'],
            default='both',
            help='Ação a ser executada: archive, cleanup ou both'
        )
        parser.add_argument(
            '--retention-days',
            type=int,
            default=365,
            help='Dias de retenção para logs ativos (padrão: 365)'
        )
        parser.add_argument(
            '--archive-days',
            type=int,
            default=90,
            help='Dias antes do arquivamento (padrão: 90)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Executa sem fazer alterações (apenas mostra o que seria feito)'
        )
        parser.add_argument(
            '--compress',
            action='store_true',
            help='Comprime arquivos de arquivo'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Iniciando gerenciamento de logs de auditoria...'))
        
        action = options['action']
        retention_days = options['retention_days']
        archive_days = options['archive_days']
        dry_run = options['dry_run']
        compress = options['compress']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('MODO DRY-RUN: Nenhuma alteração será feita'))
        
        if action in ['archive', 'both']:
            self.archive_old_logs(archive_days, dry_run, compress)
        
        if action in ['cleanup', 'both']:
            self.cleanup_old_logs(retention_days, dry_run)
        
        self.stdout.write(self.style.SUCCESS('Gerenciamento de logs concluído!'))
    
    def archive_old_logs(self, archive_days, dry_run, compress):
        """Arquiva logs antigos em arquivos."""
        self.stdout.write('Arquivando logs antigos...')
        
        cutoff_date = timezone.now() - timedelta(days=archive_days)
        
        # Busca logs para arquivar
        logs_to_archive = AuditLog.objects.filter(
            timestamp__lt=cutoff_date
        ).order_by('timestamp')
        
        total_logs = logs_to_archive.count()
        self.stdout.write(f'Encontrados {total_logs} logs para arquivar')
        
        if total_logs == 0:
            return
        
        if dry_run:
            self.stdout.write(f'DRY-RUN: {total_logs} logs seriam arquivados')
            return
        
        # Cria diretório de arquivo se não existir
        archive_dir = os.path.join(settings.BASE_DIR, 'logs', 'archive')
        os.makedirs(archive_dir, exist_ok=True)
        
        # Agrupa logs por mês para arquivamento
        logs_by_month = {}
        for log in logs_to_archive:
            month_key = log.timestamp.strftime('%Y-%m')
            if month_key not in logs_by_month:
                logs_by_month[month_key] = []
            logs_by_month[month_key].append(log)
        
        archived_count = 0
        for month, logs in logs_by_month.items():
            archive_file = os.path.join(archive_dir, f'audit_logs_{month}.json')
            
            # Prepara dados para arquivamento
            archive_data = []
            log_ids = []
            
            for log in logs:
                archive_data.append({
                    'id': log.id,
                    'user_id': log.user.id if log.user else None,
                    'username': log.user.username if log.user else None,
                    'action': log.action,
                    'resource': log.resource,
                    'ip_address': str(log.ip_address) if log.ip_address else None,
                    'user_agent': log.user_agent,
                    'request_path': log.request_path,
                    'request_method': log.request_method,
                    'response_status': log.response_status,
                    'success': log.success,
                    'request_id': log.request_id,
                    'timestamp': log.timestamp.isoformat()
                })
                log_ids.append(log.id)
            
            # Salva arquivo de arquivo
            if compress:
                archive_file += '.gz'
                with gzip.open(archive_file, 'wt', encoding='utf-8') as f:
                    json.dump(archive_data, f, indent=2, ensure_ascii=False)
            else:
                with open(archive_file, 'w', encoding='utf-8') as f:
                    json.dump(archive_data, f, indent=2, ensure_ascii=False)
            
            # Remove logs do banco após arquivamento
            AuditLog.objects.filter(id__in=log_ids).delete()
            archived_count += len(logs)
            
            self.stdout.write(f'Arquivados {len(logs)} logs para {month}')
        
        self.stdout.write(
            self.style.SUCCESS(f'Total de {archived_count} logs arquivados')
        )
    
    def cleanup_old_logs(self, retention_days, dry_run):
        """Remove logs muito antigos definitivamente."""
        self.stdout.write('Limpando logs muito antigos...')
        
        cutoff_date = timezone.now() - timedelta(days=retention_days)
        
        # Logs de auditoria
        old_logs = AuditLog.objects.filter(timestamp__lt=cutoff_date)
        logs_count = old_logs.count()
        
        # Alertas de segurança resolvidos antigos
        old_alerts = SecurityAlert.objects.filter(
            created_at__lt=cutoff_date,
            status__in=['RESOLVED', 'FALSE_POSITIVE']
        )
        alerts_count = old_alerts.count()
        
        self.stdout.write(f'Encontrados {logs_count} logs e {alerts_count} alertas para remoção')
        
        if dry_run:
            self.stdout.write(f'DRY-RUN: {logs_count} logs e {alerts_count} alertas seriam removidos')
            return
        
        if logs_count > 0:
            old_logs.delete()
            self.stdout.write(f'Removidos {logs_count} logs antigos')
        
        if alerts_count > 0:
            old_alerts.delete()
            self.stdout.write(f'Removidos {alerts_count} alertas antigos')
        
        self.stdout.write(
            self.style.SUCCESS(f'Limpeza concluída: {logs_count + alerts_count} registros removidos')
        )
    
    def get_archive_stats(self):
        """Retorna estatísticas dos arquivos de arquivo."""
        archive_dir = os.path.join(settings.BASE_DIR, 'logs', 'archive')
        
        if not os.path.exists(archive_dir):
            return {'files': 0, 'total_size': 0}
        
        files = 0
        total_size = 0
        
        for filename in os.listdir(archive_dir):
            if filename.startswith('audit_logs_'):
                files += 1
                file_path = os.path.join(archive_dir, filename)
                total_size += os.path.getsize(file_path)
        
        return {
            'files': files,
            'total_size': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2)
        }