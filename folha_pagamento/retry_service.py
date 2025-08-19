"""
Serviço para sistema de retry e tratamento de falhas
"""
import time
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db import transaction
from django.conf import settings
from functools import wraps
import uuid

logger = logging.getLogger(__name__)


class RetryConfiguration:
    """Configuração para tentativas de retry"""
    
    def __init__(self, 
                 max_attempts: int = 3,
                 initial_delay: float = 1.0,
                 max_delay: float = 60.0,
                 exponential_base: float = 2.0,
                 jitter: bool = True):
        self.max_attempts = max_attempts
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter


# Importa o modelo do models.py
from .models import RetryableTask


class RetryService:
    """Serviço principal para gerenciamento de retry"""
    
    def __init__(self):
        self.task_handlers = {}
        self.register_default_handlers()
    
    def register_handler(self, task_type: str, handler: Callable):
        """Registra um handler para um tipo de tarefa"""
        self.task_handlers[task_type] = handler
    
    def register_default_handlers(self):
        """Registra handlers padrão"""
        from .esocial_service import ESocialExportService
        from .accounting_service import AccountingReportService
        
        self.register_handler('esocial_export', self._handle_esocial_export)
        self.register_handler('accounting_report', self._handle_accounting_report)
        self.register_handler('payslip_generation', self._handle_payslip_generation)
    
    def create_task(self, 
                   task_name: str,
                   task_type: str,
                   parameters: Dict[str, Any],
                   max_attempts: int = 3,
                   user=None) -> RetryableTask:
        """Cria uma nova tarefa reexecutável"""
        task = RetryableTask.objects.create(
            task_name=task_name,
            task_type=task_type,
            parameters=parameters,
            max_attempts=max_attempts,
            created_by=user
        )
        
        task.add_log_entry(f"Tarefa criada: {task_name}")
        logger.info(f"Tarefa criada: {task.id} - {task_name}")
        
        return task
    
    def execute_task(self, task: RetryableTask) -> bool:
        """Executa uma tarefa"""
        if not task.can_retry():
            logger.warning(f"Tarefa {task.id} não pode ser executada")
            return False
        
        task.mark_as_running()
        task.add_log_entry(f"Iniciando execução (tentativa {task.current_attempt})")
        
        try:
            # Busca handler para o tipo de tarefa
            handler = self.task_handlers.get(task.task_type)
            if not handler:
                raise ValueError(f"Handler não encontrado para tipo: {task.task_type}")
            
            # Executa a tarefa
            result = handler(task.parameters)
            
            # Marca como concluída
            task.mark_as_completed(result)
            task.add_log_entry("Tarefa concluída com sucesso", 'success')
            
            logger.info(f"Tarefa {task.id} concluída com sucesso")
            return True
            
        except Exception as e:
            error_message = str(e)
            error_details = {
                'exception_type': type(e).__name__,
                'traceback': str(e)
            }
            
            task.mark_as_failed(error_message, error_details)
            task.add_log_entry(f"Erro na execução: {error_message}", 'error', error_details)
            
            logger.error(f"Erro na execução da tarefa {task.id}: {error_message}")
            return False
    
    def execute_pending_tasks(self) -> Dict[str, int]:
        """Executa todas as tarefas pendentes"""
        pending_tasks = RetryableTask.objects.filter(
            status='pending',
            next_retry_at__lte=timezone.now()
        ).order_by('created_at')
        
        results = {
            'executed': 0,
            'succeeded': 0,
            'failed': 0,
            'skipped': 0
        }
        
        for task in pending_tasks:
            results['executed'] += 1
            
            if self.execute_task(task):
                results['succeeded'] += 1
            else:
                results['failed'] += 1
        
        logger.info(f"Execução de tarefas pendentes: {results}")
        return results
    
    def _handle_esocial_export(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Handler para exportação eSocial"""
        from .esocial_service import ESocialExportService
        from .models import PayrollPeriod
        
        period_id = parameters.get('period_id')
        format_type = parameters.get('format', 'json')
        
        if not period_id:
            raise ValueError("period_id é obrigatório para exportação eSocial")
        
        try:
            period = PayrollPeriod.objects.get(id=period_id)
        except PayrollPeriod.DoesNotExist:
            raise ValueError(f"Período não encontrado: {period_id}")
        
        service = ESocialExportService()
        esocial_data = service.export_payroll_to_esocial(period)
        
        if format_type == 'xml':
            content = service.export_to_xml(esocial_data)
        else:
            content = service.export_to_json(esocial_data)
        
        return {
            'period_id': str(period_id),
            'format': format_type,
            'data_size': len(content),
            'employees_count': len(esocial_data.get('funcionarios', [])),
            'export_timestamp': timezone.now().isoformat()
        }
    
    def _handle_accounting_report(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Handler para relatório contábil"""
        from .accounting_service import AccountingReportService
        from .models import PayrollPeriod
        
        period_id = parameters.get('period_id')
        format_type = parameters.get('format', 'json')
        
        if not period_id:
            raise ValueError("period_id é obrigatório para relatório contábil")
        
        try:
            period = PayrollPeriod.objects.get(id=period_id)
        except PayrollPeriod.DoesNotExist:
            raise ValueError(f"Período não encontrado: {period_id}")
        
        service = AccountingReportService()
        report_content = service.generate_accounting_report(period, format_type)
        
        return {
            'period_id': str(period_id),
            'format': format_type,
            'report_size': len(report_content),
            'generation_timestamp': timezone.now().isoformat()
        }
    
    def _handle_payslip_generation(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Handler para geração de contracheques"""
        from .services import PayrollService
        from .models import PayrollCalculation
        
        calculation_ids = parameters.get('calculation_ids', [])
        
        if not calculation_ids:
            raise ValueError("calculation_ids é obrigatório para geração de contracheques")
        
        service = PayrollService()
        generated_payslips = []
        
        for calc_id in calculation_ids:
            try:
                calculation = PayrollCalculation.objects.get(id=calc_id)
                payslip = service.generate_payslip(calculation)
                generated_payslips.append(str(payslip.id))
            except PayrollCalculation.DoesNotExist:
                logger.warning(f"Cálculo não encontrado: {calc_id}")
                continue
        
        return {
            'requested_calculations': len(calculation_ids),
            'generated_payslips': len(generated_payslips),
            'payslip_ids': generated_payslips,
            'generation_timestamp': timezone.now().isoformat()
        }
    
    def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """Obtém status de uma tarefa"""
        try:
            task = RetryableTask.objects.get(id=task_id)
            return {
                'id': str(task.id),
                'name': task.task_name,
                'type': task.task_type,
                'status': task.status,
                'current_attempt': task.current_attempt,
                'max_attempts': task.max_attempts,
                'created_at': task.created_at.isoformat(),
                'next_retry_at': task.next_retry_at.isoformat() if task.next_retry_at else None,
                'error_message': task.error_message,
                'execution_log': task.execution_log[-5:] if task.execution_log else []  # Últimas 5 entradas
            }
        except RetryableTask.DoesNotExist:
            raise ValueError(f"Tarefa não encontrada: {task_id}")
    
    def cancel_task(self, task_id: str) -> bool:
        """Cancela uma tarefa"""
        try:
            task = RetryableTask.objects.get(id=task_id)
            if task.status in ['pending', 'failed']:
                task.status = 'cancelled'
                task.save(update_fields=['status'])
                task.add_log_entry("Tarefa cancelada pelo usuário")
                return True
            return False
        except RetryableTask.DoesNotExist:
            return False
    
    def cleanup_old_tasks(self, days: int = 30) -> int:
        """Remove tarefas antigas concluídas ou canceladas"""
        cutoff_date = timezone.now() - timedelta(days=days)
        
        old_tasks = RetryableTask.objects.filter(
            status__in=['completed', 'cancelled'],
            updated_at__lt=cutoff_date
        )
        
        count = old_tasks.count()
        old_tasks.delete()
        
        logger.info(f"Removidas {count} tarefas antigas")
        return count


def retry_on_failure(max_attempts: int = 3, 
                    delay: float = 1.0,
                    exponential_backoff: bool = True,
                    exceptions: tuple = (Exception,)):
    """
    Decorator para retry automático de funções
    
    Args:
        max_attempts: Número máximo de tentativas
        delay: Delay inicial entre tentativas
        exponential_backoff: Se deve usar backoff exponencial
        exceptions: Tupla de exceções que devem gerar retry
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_attempts - 1:
                        # Última tentativa, relança a exceção
                        raise e
                    
                    # Calcula delay
                    current_delay = delay
                    if exponential_backoff:
                        current_delay = delay * (2 ** attempt)
                    
                    logger.warning(
                        f"Tentativa {attempt + 1} falhou para {func.__name__}: {str(e)}. "
                        f"Tentando novamente em {current_delay}s"
                    )
                    
                    time.sleep(current_delay)
            
            # Se chegou aqui, todas as tentativas falharam
            raise last_exception
        
        return wrapper
    return decorator


# Exemplo de uso do decorator
@retry_on_failure(max_attempts=3, delay=2.0, exponential_backoff=True)
def example_api_call():
    """Exemplo de função que pode falhar e precisa de retry"""
    import requests
    response = requests.get('https://api.example.com/data', timeout=10)
    response.raise_for_status()
    return response.json()