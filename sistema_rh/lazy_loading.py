"""
Sistema de lazy loading para otimização de performance
"""
from typing import Any, Dict, List, Optional, Callable
from django.db.models import QuerySet, Prefetch
from django.core.paginator import Paginator
from django.http import JsonResponse
import json
import logging

logger = logging.getLogger(__name__)


class LazyQuerySet:
    """Wrapper para QuerySets com lazy loading otimizado"""
    
    def __init__(self, queryset: QuerySet, page_size: int = 50):
        self.queryset = queryset
        self.page_size = page_size
        self._count = None
        self._prefetch_related = []
        self._select_related = []
    
    def prefetch_related(self, *lookups):
        """Adiciona prefetch_related ao queryset"""
        self._prefetch_related.extend(lookups)
        return self
    
    def select_related(self, *fields):
        """Adiciona select_related ao queryset"""
        self._select_related.extend(fields)
        return self
    
    def get_page(self, page_number: int = 1) -> Dict[str, Any]:
        """Retorna uma página específica dos dados"""
        # Aplica otimizações
        optimized_qs = self.queryset
        if self._select_related:
            optimized_qs = optimized_qs.select_related(*self._select_related)
        if self._prefetch_related:
            optimized_qs = optimized_qs.prefetch_related(*self._prefetch_related)
        
        paginator = Paginator(optimized_qs, self.page_size)
        page = paginator.get_page(page_number)
        
        return {
            'results': list(page.object_list.values()),
            'count': paginator.count,
            'num_pages': paginator.num_pages,
            'current_page': page_number,
            'has_next': page.has_next(),
            'has_previous': page.has_previous(),
            'next_page': page.next_page_number() if page.has_next() else None,
            'previous_page': page.previous_page_number() if page.has_previous() else None,
        }
    
    def get_count(self) -> int:
        """Retorna contagem total com cache"""
        if self._count is None:
            self._count = self.queryset.count()
        return self._count


class LazyDataLoader:
    """Carregador de dados com lazy loading inteligente"""
    
    def __init__(self):
        self.loaders = {}
    
    def register_loader(self, name: str, loader_func: Callable):
        """Registra um carregador de dados"""
        self.loaders[name] = loader_func
    
    def load_data(self, loader_name: str, **kwargs) -> Any:
        """Carrega dados usando o loader especificado"""
        if loader_name not in self.loaders:
            raise ValueError(f"Loader '{loader_name}' não encontrado")
        
        return self.loaders[loader_name](**kwargs)


# Instância global do lazy data loader
lazy_loader = LazyDataLoader()


def lazy_load_employees(department_id: Optional[int] = None, 
                       active_only: bool = True, 
                       page: int = 1, 
                       page_size: int = 50) -> Dict[str, Any]:
    """Carregamento lazy de funcionários com otimizações"""
    from authentication.models import Employee
    
    queryset = Employee.objects.all()
    
    if department_id:
        queryset = queryset.filter(department_id=department_id)
    
    if active_only:
        queryset = queryset.filter(status='active')
    
    # Otimizações de query
    lazy_qs = LazyQuerySet(queryset, page_size)
    lazy_qs.select_related('user', 'department')
    lazy_qs.prefetch_related('roles', 'time_records')
    
    return lazy_qs.get_page(page)


def lazy_load_payroll_data(period_id: int, 
                          employee_id: Optional[int] = None,
                          page: int = 1,
                          page_size: int = 30) -> Dict[str, Any]:
    """Carregamento lazy de dados de folha de pagamento"""
    from folha_pagamento.models import PayrollCalculation
    
    queryset = PayrollCalculation.objects.filter(period_id=period_id)
    
    if employee_id:
        queryset = queryset.filter(employee_id=employee_id)
    
    lazy_qs = LazyQuerySet(queryset, page_size)
    lazy_qs.select_related('employee', 'period')
    lazy_qs.prefetch_related('salary_components')
    
    return lazy_qs.get_page(page)


def lazy_load_time_records(employee_id: Optional[int] = None,
                          start_date: Optional[str] = None,
                          end_date: Optional[str] = None,
                          page: int = 1,
                          page_size: int = 100) -> Dict[str, Any]:
    """Carregamento lazy de registros de ponto"""
    from controle_ponto.models import TimeRecord
    
    queryset = TimeRecord.objects.all()
    
    if employee_id:
        queryset = queryset.filter(employee_id=employee_id)
    
    if start_date:
        queryset = queryset.filter(timestamp__date__gte=start_date)
    
    if end_date:
        queryset = queryset.filter(timestamp__date__lte=end_date)
    
    lazy_qs = LazyQuerySet(queryset, page_size)
    lazy_qs.select_related('employee')
    lazy_qs = lazy_qs.queryset.order_by('-timestamp')
    
    return LazyQuerySet(lazy_qs, page_size).get_page(page)


def lazy_load_vacation_requests(employee_id: Optional[int] = None,
                               status: Optional[str] = None,
                               page: int = 1,
                               page_size: int = 20) -> Dict[str, Any]:
    """Carregamento lazy de solicitações de férias"""
    from gestao_ferias.models import VacationRequest
    
    queryset = VacationRequest.objects.all()
    
    if employee_id:
        queryset = queryset.filter(employee_id=employee_id)
    
    if status:
        queryset = queryset.filter(status=status)
    
    lazy_qs = LazyQuerySet(queryset, page_size)
    lazy_qs.select_related('employee', 'approved_by')
    lazy_qs = lazy_qs.queryset.order_by('-created_at')
    
    return LazyQuerySet(lazy_qs, page_size).get_page(page)


def lazy_load_reports_data(report_type: str, 
                          filters: Dict[str, Any],
                          page: int = 1,
                          page_size: int = 50) -> Dict[str, Any]:
    """Carregamento lazy de dados de relatórios"""
    from relatorios_gerenciais.models import ReportData
    
    queryset = ReportData.objects.filter(report_type=report_type)
    
    # Aplica filtros dinamicamente
    for field, value in filters.items():
        if value is not None:
            queryset = queryset.filter(**{field: value})
    
    lazy_qs = LazyQuerySet(queryset, page_size)
    lazy_qs = lazy_qs.queryset.order_by('-created_at')
    
    return LazyQuerySet(lazy_qs, page_size).get_page(page)


# Registra os loaders
lazy_loader.register_loader('employees', lazy_load_employees)
lazy_loader.register_loader('payroll', lazy_load_payroll_data)
lazy_loader.register_loader('time_records', lazy_load_time_records)
lazy_loader.register_loader('vacation_requests', lazy_load_vacation_requests)
lazy_loader.register_loader('reports', lazy_load_reports_data)


class LazyLoadMixin:
    """Mixin para views com lazy loading"""
    
    lazy_loader_name = None
    default_page_size = 50
    
    def get_lazy_data(self, request, **kwargs):
        """Retorna dados com lazy loading"""
        if not self.lazy_loader_name:
            raise NotImplementedError("lazy_loader_name deve ser definido")
        
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', self.default_page_size))
        
        # Limita page_size para evitar sobrecarga
        page_size = min(page_size, 200)
        
        loader_kwargs = {
            'page': page,
            'page_size': page_size,
            **kwargs
        }
        
        # Adiciona parâmetros da query string
        for key, value in request.GET.items():
            if key not in ['page', 'page_size'] and value:
                loader_kwargs[key] = value
        
        return lazy_loader.load_data(self.lazy_loader_name, **loader_kwargs)


def optimize_queryset(queryset: QuerySet, 
                     select_related: List[str] = None,
                     prefetch_related: List[str] = None,
                     only_fields: List[str] = None,
                     defer_fields: List[str] = None) -> QuerySet:
    """
    Otimiza QuerySet com várias técnicas
    
    Args:
        queryset: QuerySet a ser otimizado
        select_related: Campos para select_related
        prefetch_related: Campos para prefetch_related
        only_fields: Campos para carregar apenas (only)
        defer_fields: Campos para adiar carregamento (defer)
    
    Returns:
        QuerySet otimizado
    """
    if select_related:
        queryset = queryset.select_related(*select_related)
    
    if prefetch_related:
        queryset = queryset.prefetch_related(*prefetch_related)
    
    if only_fields:
        queryset = queryset.only(*only_fields)
    
    if defer_fields:
        queryset = queryset.defer(*defer_fields)
    
    return queryset


def create_optimized_prefetch(related_name: str, 
                            queryset: QuerySet = None,
                            to_attr: str = None) -> Prefetch:
    """
    Cria Prefetch otimizado para relacionamentos
    
    Args:
        related_name: Nome do relacionamento
        queryset: QuerySet customizado para o prefetch
        to_attr: Atributo para armazenar o resultado
    
    Returns:
        Objeto Prefetch otimizado
    """
    return Prefetch(
        related_name,
        queryset=queryset,
        to_attr=to_attr
    )