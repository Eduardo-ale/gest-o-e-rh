"""
Sistema de paginação otimizada para performance
"""
from typing import Dict, Any, Optional
from rest_framework.pagination import PageNumberPagination, LimitOffsetPagination
from rest_framework.response import Response
from django.core.paginator import Paginator
from django.db.models import QuerySet
from collections import OrderedDict
import math


class OptimizedPageNumberPagination(PageNumberPagination):
    """Paginação otimizada com cache e metadados extras"""
    
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 200
    
    def get_paginated_response(self, data):
        """Resposta paginada com metadados otimizados"""
        return Response(OrderedDict([
            ('count', self.page.paginator.count),
            ('total_pages', self.page.paginator.num_pages),
            ('current_page', self.page.number),
            ('page_size', self.get_page_size(self.request)),
            ('has_next', self.page.has_next()),
            ('has_previous', self.page.has_previous()),
            ('next', self.get_next_link()),
            ('previous', self.get_previous_link()),
            ('results', data)
        ]))
    
    def get_page_size(self, request):
        """Obtém tamanho da página com validação"""
        if self.page_size_query_param:
            try:
                page_size = int(request.query_params[self.page_size_query_param])
                if page_size > 0:
                    return min(page_size, self.max_page_size)
            except (KeyError, ValueError):
                pass
        return self.page_size


class CursorPagination(PageNumberPagination):
    """Paginação por cursor para grandes datasets"""
    
    page_size = 50
    cursor_query_param = 'cursor'
    ordering = '-id'
    
    def paginate_queryset(self, queryset, request, view=None):
        """Paginação usando cursor para performance em grandes datasets"""
        cursor = request.query_params.get(self.cursor_query_param)
        
        if cursor:
            try:
                cursor_id = int(cursor)
                if self.ordering.startswith('-'):
                    field_name = self.ordering[1:]
                    queryset = queryset.filter(**{f'{field_name}__lt': cursor_id})
                else:
                    queryset = queryset.filter(**{f'{self.ordering}__gt': cursor_id})
            except (ValueError, TypeError):
                pass
        
        queryset = queryset.order_by(self.ordering)
        page = list(queryset[:self.page_size + 1])  # +1 para verificar se há próxima página
        
        self.has_next = len(page) > self.page_size
        if self.has_next:
            page = page[:-1]
        
        self.page_data = page
        return page
    
    def get_paginated_response(self, data):
        """Resposta com cursor pagination"""
        next_cursor = None
        if self.has_next and self.page_data:
            last_item = self.page_data[-1]
            if self.ordering.startswith('-'):
                field_name = self.ordering[1:]
            else:
                field_name = self.ordering
            next_cursor = getattr(last_item, field_name)
        
        return Response(OrderedDict([
            ('has_next', self.has_next),
            ('next_cursor', next_cursor),
            ('page_size', self.page_size),
            ('results', data)
        ]))


class SmartPagination:
    """Paginação inteligente que escolhe a melhor estratégia"""
    
    def __init__(self, queryset: QuerySet, request, 
                 small_dataset_threshold: int = 1000):
        self.queryset = queryset
        self.request = request
        self.small_dataset_threshold = small_dataset_threshold
    
    def get_paginated_data(self) -> Dict[str, Any]:
        """Retorna dados paginados usando a melhor estratégia"""
        count = self.queryset.count()
        
        if count <= self.small_dataset_threshold:
            # Para datasets pequenos, usa paginação normal
            return self._paginate_small_dataset()
        else:
            # Para datasets grandes, usa cursor pagination
            return self._paginate_large_dataset()
    
    def _paginate_small_dataset(self) -> Dict[str, Any]:
        """Paginação para datasets pequenos"""
        paginator = OptimizedPageNumberPagination()
        page = paginator.paginate_queryset(self.queryset, self.request)
        
        return {
            'type': 'page_number',
            'data': page,
            'pagination_info': {
                'count': paginator.page.paginator.count,
                'num_pages': paginator.page.paginator.num_pages,
                'current_page': paginator.page.number,
                'has_next': paginator.page.has_next(),
                'has_previous': paginator.page.has_previous(),
            }
        }
    
    def _paginate_large_dataset(self) -> Dict[str, Any]:
        """Paginação para datasets grandes"""
        paginator = CursorPagination()
        page = paginator.paginate_queryset(self.queryset, self.request)
        
        return {
            'type': 'cursor',
            'data': page,
            'pagination_info': {
                'has_next': paginator.has_next,
                'cursor_field': paginator.ordering,
                'page_size': paginator.page_size,
            }
        }


class InfiniteScrollPagination(LimitOffsetPagination):
    """Paginação para infinite scroll"""
    
    default_limit = 20
    limit_query_param = 'limit'
    offset_query_param = 'offset'
    max_limit = 100
    
    def get_paginated_response(self, data):
        """Resposta otimizada para infinite scroll"""
        return Response(OrderedDict([
            ('count', self.count),
            ('has_more', self.offset + self.limit < self.count),
            ('next_offset', self.offset + self.limit if self.offset + self.limit < self.count else None),
            ('current_offset', self.offset),
            ('limit', self.limit),
            ('results', data)
        ]))


class BatchPagination:
    """Paginação em lotes para processamento eficiente"""
    
    def __init__(self, queryset: QuerySet, batch_size: int = 1000):
        self.queryset = queryset
        self.batch_size = batch_size
        self.total_count = None
    
    def get_batches(self):
        """Generator que retorna lotes de dados"""
        if self.total_count is None:
            self.total_count = self.queryset.count()
        
        total_batches = math.ceil(self.total_count / self.batch_size)
        
        for batch_num in range(total_batches):
            offset = batch_num * self.batch_size
            batch = self.queryset[offset:offset + self.batch_size]
            
            yield {
                'batch_number': batch_num + 1,
                'total_batches': total_batches,
                'batch_size': len(batch),
                'offset': offset,
                'data': batch
            }
    
    def process_in_batches(self, processor_func):
        """Processa dados em lotes usando uma função"""
        results = []
        
        for batch_info in self.get_batches():
            batch_result = processor_func(batch_info['data'])
            results.append({
                'batch_number': batch_info['batch_number'],
                'result': batch_result
            })
        
        return results


class PaginationMixin:
    """Mixin para views com paginação otimizada"""
    
    def get_pagination_class(self):
        """Retorna classe de paginação baseada no contexto"""
        # Para APIs móveis, usa infinite scroll
        if self.request.META.get('HTTP_USER_AGENT', '').lower().find('mobile') != -1:
            return InfiniteScrollPagination
        
        # Para datasets grandes, usa cursor
        if hasattr(self, 'queryset') and self.queryset.count() > 10000:
            return CursorPagination
        
        # Default: paginação otimizada
        return OptimizedPageNumberPagination
    
    def paginate_queryset_smart(self, queryset):
        """Paginação inteligente baseada no contexto"""
        smart_paginator = SmartPagination(queryset, self.request)
        return smart_paginator.get_paginated_data()


def optimize_pagination_queries(queryset: QuerySet, 
                              select_related: list = None,
                              prefetch_related: list = None) -> QuerySet:
    """
    Otimiza queries para paginação
    
    Args:
        queryset: QuerySet a ser otimizado
        select_related: Campos para select_related
        prefetch_related: Campos para prefetch_related
    
    Returns:
        QuerySet otimizado para paginação
    """
    if select_related:
        queryset = queryset.select_related(*select_related)
    
    if prefetch_related:
        queryset = queryset.prefetch_related(*prefetch_related)
    
    return queryset


def create_paginated_response(data: list, 
                            total_count: int,
                            page: int,
                            page_size: int,
                            extra_data: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Cria resposta paginada padronizada
    
    Args:
        data: Lista de dados
        total_count: Total de registros
        page: Página atual
        page_size: Tamanho da página
        extra_data: Dados extras para incluir na resposta
    
    Returns:
        Dicionário com resposta paginada
    """
    total_pages = math.ceil(total_count / page_size)
    
    response = {
        'count': total_count,
        'total_pages': total_pages,
        'current_page': page,
        'page_size': page_size,
        'has_next': page < total_pages,
        'has_previous': page > 1,
        'results': data
    }
    
    if extra_data:
        response.update(extra_data)
    
    return response