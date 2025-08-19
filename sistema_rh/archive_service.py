"""
Serviço para consultar e gerenciar logs arquivados.
"""
import os
import json
import gzip
from datetime import datetime
from django.conf import settings
from typing import List, Dict, Optional


class ArchiveService:
    """Serviço para acessar logs arquivados."""
    
    def __init__(self):
        self.archive_dir = os.path.join(settings.BASE_DIR, 'logs', 'archive')
    
    def search_archived_logs(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        user_id: Optional[int] = None,
        username: Optional[str] = None,
        action: Optional[str] = None,
        resource: Optional[str] = None,
        ip_address: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """
        Busca logs nos arquivos baseado nos critérios fornecidos.
        
        Args:
            start_date: Data inicial da busca
            end_date: Data final da busca
            user_id: ID do usuário
            username: Nome do usuário
            action: Ação executada
            resource: Recurso acessado
            ip_address: Endereço IP
            limit: Limite de resultados
        
        Returns:
            Lista de logs que atendem aos critérios
        """
        if not os.path.exists(self.archive_dir):
            return []
        
        results = []
        files_to_search = self._get_relevant_archive_files(start_date, end_date)
        
        for file_path in files_to_search:
            if len(results) >= limit:
                break
            
            logs = self._read_archive_file(file_path)
            
            for log in logs:
                if len(results) >= limit:
                    break
                
                if self._matches_criteria(
                    log, start_date, end_date, user_id, username,
                    action, resource, ip_address
                ):
                    results.append(log)
        
        return results[:limit]
    
    def get_archive_statistics(self) -> Dict:
        """Retorna estatísticas dos arquivos de arquivo."""
        if not os.path.exists(self.archive_dir):
            return {
                'total_files': 0,
                'total_size_mb': 0,
                'oldest_archive': None,
                'newest_archive': None,
                'total_logs': 0
            }
        
        files = []
        total_size = 0
        total_logs = 0
        
        for filename in os.listdir(self.archive_dir):
            if filename.startswith('audit_logs_'):
                file_path = os.path.join(self.archive_dir, filename)
                file_size = os.path.getsize(file_path)
                total_size += file_size
                
                # Extrai data do nome do arquivo
                try:
                    date_part = filename.replace('audit_logs_', '').replace('.json', '').replace('.gz', '')
                    file_date = datetime.strptime(date_part, '%Y-%m')
                    files.append({
                        'filename': filename,
                        'date': file_date,
                        'size': file_size
                    })
                    
                    # Conta logs no arquivo (aproximado)
                    logs = self._read_archive_file(file_path)
                    total_logs += len(logs)
                    
                except (ValueError, Exception):
                    continue
        
        files.sort(key=lambda x: x['date'])
        
        return {
            'total_files': len(files),
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'oldest_archive': files[0]['date'].strftime('%Y-%m') if files else None,
            'newest_archive': files[-1]['date'].strftime('%Y-%m') if files else None,
            'total_logs': total_logs,
            'files': files
        }
    
    def export_archived_logs(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        format: str = 'json'
    ) -> str:
        """
        Exporta logs arquivados em formato específico.
        
        Args:
            start_date: Data inicial
            end_date: Data final
            format: Formato de exportação ('json' ou 'csv')
        
        Returns:
            Caminho do arquivo exportado
        """
        logs = self.search_archived_logs(
            start_date=start_date,
            end_date=end_date,
            limit=10000  # Limite maior para exportação
        )
        
        export_dir = os.path.join(settings.BASE_DIR, 'logs', 'exports')
        os.makedirs(export_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if format == 'json':
            export_file = os.path.join(export_dir, f'archived_logs_{timestamp}.json')
            with open(export_file, 'w', encoding='utf-8') as f:
                json.dump(logs, f, indent=2, ensure_ascii=False)
        
        elif format == 'csv':
            import csv
            export_file = os.path.join(export_dir, f'archived_logs_{timestamp}.csv')
            
            if logs:
                with open(export_file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=logs[0].keys())
                    writer.writeheader()
                    writer.writerows(logs)
        
        return export_file
    
    def _get_relevant_archive_files(
        self,
        start_date: Optional[datetime],
        end_date: Optional[datetime]
    ) -> List[str]:
        """Retorna lista de arquivos relevantes para o período."""
        if not os.path.exists(self.archive_dir):
            return []
        
        files = []
        
        for filename in os.listdir(self.archive_dir):
            if not filename.startswith('audit_logs_'):
                continue
            
            file_path = os.path.join(self.archive_dir, filename)
            
            # Se não há filtro de data, inclui todos os arquivos
            if not start_date and not end_date:
                files.append(file_path)
                continue
            
            # Extrai data do arquivo
            try:
                date_part = filename.replace('audit_logs_', '').replace('.json', '').replace('.gz', '')
                file_date = datetime.strptime(date_part, '%Y-%m')
                
                # Verifica se o arquivo está no período
                if start_date and file_date < start_date.replace(day=1):
                    continue
                if end_date and file_date > end_date.replace(day=1):
                    continue
                
                files.append(file_path)
                
            except ValueError:
                continue
        
        return sorted(files)
    
    def _read_archive_file(self, file_path: str) -> List[Dict]:
        """Lê um arquivo de arquivo e retorna os logs."""
        try:
            if file_path.endswith('.gz'):
                with gzip.open(file_path, 'rt', encoding='utf-8') as f:
                    return json.load(f)
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception:
            return []
    
    def _matches_criteria(
        self,
        log: Dict,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        user_id: Optional[int],
        username: Optional[str],
        action: Optional[str],
        resource: Optional[str],
        ip_address: Optional[str]
    ) -> bool:
        """Verifica se um log atende aos critérios de busca."""
        
        # Verifica data
        if start_date or end_date:
            try:
                log_date = datetime.fromisoformat(log['timestamp'].replace('Z', '+00:00'))
                if start_date and log_date < start_date:
                    return False
                if end_date and log_date > end_date:
                    return False
            except (ValueError, KeyError):
                return False
        
        # Verifica usuário
        if user_id and log.get('user_id') != user_id:
            return False
        
        if username and log.get('username', '').lower() != username.lower():
            return False
        
        # Verifica ação
        if action and log.get('action') != action:
            return False
        
        # Verifica recurso
        if resource and log.get('resource') != resource:
            return False
        
        # Verifica IP
        if ip_address and log.get('ip_address') != ip_address:
            return False
        
        return True


# Instância global do serviço de arquivo
archive_service = ArchiveService()