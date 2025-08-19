"""
Serviço para armazenamento seguro de documentos de férias
"""
import os
import hashlib
from pathlib import Path
from typing import Optional, Tuple
from django.conf import settings
from django.core.files.storage import default_storage
from django.contrib.auth.models import User
from django.utils import timezone
from .models import VacationDocument, VacationApproval


class VacationDocumentStorage:
    """Serviço para armazenamento seguro de documentos de férias"""
    
    def __init__(self):
        # Diretório base para documentos de férias
        self.base_path = getattr(settings, 'VACATION_DOCUMENTS_PATH', 'vacation_documents')
        self.ensure_directory_exists()
    
    def ensure_directory_exists(self):
        """Garante que o diretório base existe"""
        full_path = os.path.join(settings.MEDIA_ROOT, self.base_path)
        Path(full_path).mkdir(parents=True, exist_ok=True)
    
    def store_document(
        self,
        approval: VacationApproval,
        document_type: str,
        pdf_content: bytes,
        generated_by: User
    ) -> VacationDocument:
        """
        Armazena um documento de férias de forma segura
        
        Args:
            approval: Aprovação de férias
            document_type: Tipo do documento ('aviso', 'recibo', 'comunicacao', 'bundle')
            pdf_content: Conteúdo do PDF em bytes
            generated_by: Usuário que gerou o documento
            
        Returns:
            VacationDocument: Documento armazenado
        """
        # Gerar nome do arquivo
        file_name = self._generate_file_name(approval, document_type)
        
        # Calcular hash do arquivo para integridade
        file_hash = self._calculate_file_hash(pdf_content)
        
        # Definir caminho do arquivo
        file_path = self._get_file_path(approval, file_name)
        
        # Salvar arquivo fisicamente
        full_path = os.path.join(settings.MEDIA_ROOT, file_path)
        
        # Criar diretórios se não existirem
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        
        with open(full_path, 'wb') as f:
            f.write(pdf_content)
        
        # Criar ou atualizar registro no banco
        document, created = VacationDocument.objects.update_or_create(
            vacation_approval=approval,
            document_type=document_type,
            defaults={
                'file_name': file_name,
                'file_path': file_path,
                'file_size': len(pdf_content),
                'file_hash': file_hash,
                'generated_by': generated_by,
                'status': 'gerado'
            }
        )
        
        return document
    
    def retrieve_document(
        self,
        document: VacationDocument,
        user: User
    ) -> Optional[bytes]:
        """
        Recupera um documento armazenado
        
        Args:
            document: Documento a ser recuperado
            user: Usuário que está acessando
            
        Returns:
            bytes: Conteúdo do documento ou None se não encontrado
        """
        try:
            full_path = os.path.join(settings.MEDIA_ROOT, document.file_path)
            
            if not os.path.exists(full_path):
                return None
            
            with open(full_path, 'rb') as f:
                content = f.read()
            
            # Verificar integridade do arquivo
            if not self._verify_file_integrity(content, document.file_hash):
                raise ValueError("Integridade do arquivo comprometida")
            
            # Registrar acesso
            document.record_access(user)
            
            return content
            
        except Exception as e:
            # Log do erro
            print(f"Erro ao recuperar documento {document.id}: {str(e)}")
            return None
    
    def delete_document(self, document: VacationDocument) -> bool:
        """
        Remove um documento do armazenamento
        
        Args:
            document: Documento a ser removido
            
        Returns:
            bool: True se removido com sucesso
        """
        try:
            full_path = os.path.join(settings.MEDIA_ROOT, document.file_path)
            
            if os.path.exists(full_path):
                os.remove(full_path)
            
            document.delete()
            return True
            
        except Exception as e:
            print(f"Erro ao remover documento {document.id}: {str(e)}")
            return False
    
    def archive_document(self, document: VacationDocument) -> bool:
        """
        Arquiva um documento (move para diretório de arquivo)
        
        Args:
            document: Documento a ser arquivado
            
        Returns:
            bool: True se arquivado com sucesso
        """
        try:
            # Criar diretório de arquivo se não existir
            archive_path = os.path.join(self.base_path, 'archived')
            full_archive_path = os.path.join(settings.MEDIA_ROOT, archive_path)
            Path(full_archive_path).mkdir(parents=True, exist_ok=True)
            
            # Mover arquivo
            current_path = os.path.join(settings.MEDIA_ROOT, document.file_path)
            new_file_path = os.path.join(archive_path, document.file_name)
            new_full_path = os.path.join(settings.MEDIA_ROOT, new_file_path)
            
            if os.path.exists(current_path):
                os.rename(current_path, new_full_path)
                
                # Atualizar registro
                document.file_path = new_file_path
                document.status = 'arquivado'
                document.save()
                
                return True
            
            return False
            
        except Exception as e:
            print(f"Erro ao arquivar documento {document.id}: {str(e)}")
            return False
    
    def get_document_url(self, document: VacationDocument) -> str:
        """
        Retorna URL segura para acesso ao documento
        
        Args:
            document: Documento
            
        Returns:
            str: URL para download do documento
        """
        # Em produção, isso deveria gerar uma URL assinada temporária
        return f"/api/vacation-documents/{document.id}/download/"
    
    def _generate_file_name(self, approval: VacationApproval, document_type: str) -> str:
        """Gera nome único para o arquivo"""
        employee = approval.vacation_request.employee
        date_str = approval.approved_start_date.strftime('%Y%m%d')
        timestamp = timezone.now().strftime('%H%M%S')
        
        type_prefix = {
            'aviso': 'aviso_ferias',
            'recibo': 'recibo_ferias',
            'comunicacao': 'comunicacao_ferias',
            'bundle': 'documentos_ferias'
        }.get(document_type, 'documento_ferias')
        
        return f"{type_prefix}_{employee.employee_code}_{date_str}_{timestamp}.pdf"
    
    def _get_file_path(self, approval: VacationApproval, file_name: str) -> str:
        """Gera caminho do arquivo baseado na estrutura organizacional"""
        employee = approval.vacation_request.employee
        year = approval.approved_start_date.year
        month = approval.approved_start_date.month
        
        # Estrutura: vacation_documents/YYYY/MM/employee_code/filename.pdf
        return os.path.join(
            self.base_path,
            str(year),
            f"{month:02d}",
            employee.employee_code,
            file_name
        ).replace('\\', '/')  # Normalizar para sistemas Unix
    
    def _calculate_file_hash(self, content: bytes) -> str:
        """Calcula hash SHA-256 do conteúdo do arquivo"""
        return hashlib.sha256(content).hexdigest()
    
    def _verify_file_integrity(self, content: bytes, expected_hash: str) -> bool:
        """Verifica integridade do arquivo comparando hashes"""
        actual_hash = self._calculate_file_hash(content)
        return actual_hash == expected_hash
    
    def cleanup_old_documents(self, days_old: int = 365) -> int:
        """
        Remove documentos antigos do sistema
        
        Args:
            days_old: Idade em dias para considerar documento antigo
            
        Returns:
            int: Número de documentos removidos
        """
        from datetime import timedelta
        
        cutoff_date = timezone.now() - timedelta(days=days_old)
        old_documents = VacationDocument.objects.filter(
            created_at__lt=cutoff_date,
            status='arquivado'
        )
        
        removed_count = 0
        for document in old_documents:
            if self.delete_document(document):
                removed_count += 1
        
        return removed_count
    
    def get_storage_stats(self) -> dict:
        """
        Retorna estatísticas de armazenamento
        
        Returns:
            dict: Estatísticas de uso do armazenamento
        """
        documents = VacationDocument.objects.all()
        
        total_documents = documents.count()
        total_size = sum(doc.file_size for doc in documents)
        
        stats_by_type = {}
        for doc_type, _ in VacationDocument.DOCUMENT_TYPES:
            type_docs = documents.filter(document_type=doc_type)
            stats_by_type[doc_type] = {
                'count': type_docs.count(),
                'size': sum(doc.file_size for doc in type_docs)
            }
        
        stats_by_status = {}
        for status, _ in VacationDocument.STATUS_CHOICES:
            status_docs = documents.filter(status=status)
            stats_by_status[status] = {
                'count': status_docs.count(),
                'size': sum(doc.file_size for doc in status_docs)
            }
        
        return {
            'total_documents': total_documents,
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'by_type': stats_by_type,
            'by_status': stats_by_status,
            'average_size_bytes': total_size // total_documents if total_documents > 0 else 0
        }


# Instância global do serviço
document_storage = VacationDocumentStorage()