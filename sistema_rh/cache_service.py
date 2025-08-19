"""
Serviço centralizado de cache para otimização de performance
"""
import json
import hashlib
from typing import Any, Optional, Dict, List
from django.core.cache import cache, caches
from django.conf import settings
from django.db.models import QuerySet
from django.core.serializers import serialize
import logging

logger = logging.getLogger(__name__)


class CacheService:
    """Serviço centralizado para gerenciamento de cache"""
    
    def __init__(self):
        self.default_cache = cache
        self.reports_cache = caches['reports']
        self.timeouts = getattr(settings, 'CACHE_TIMEOUTS', {})
    
    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """Gera chave única para cache baseada nos parâmetros"""
        key_data = f"{prefix}:{':'.join(map(str, args))}"
        if kwargs:
            key_data += f":{json.dumps(kwargs, sort_keys=True)}"
        
        # Hash para evitar chaves muito longas
        if len(key_data) > 200:
            key_data = hashlib.md5(key_data.encode()).hexdigest()
        
        return key_data
    
    def get(self, key: str, cache_type: str = 'default') -> Any:
        """Recupera valor do cache"""
        try:
            cache_instance = getattr(self, f'{cache_type}_cache', self.default_cache)
            return cache_instance.get(key)
        except Exception as e:
            logger.error(f"Erro ao recuperar cache {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, timeout: Optional[int] = None, 
            cache_type: str = 'default') -> bool:
        """Define valor no cache"""
        try:
            cache_instance = getattr(self, f'{cache_type}_cache', self.default_cache)
            cache_instance.set(key, value, timeout)
            return True
        except Exception as e:
            logger.error(f"Erro ao definir cache {key}: {e}")
            return False
    
    def delete(self, key: str, cache_type: str = 'default') -> bool:
        """Remove valor do cache"""
        try:
            cache_instance = getattr(self, f'{cache_type}_cache', self.default_cache)
            cache_instance.delete(key)
            return True
        except Exception as e:
            logger.error(f"Erro ao deletar cache {key}: {e}")
            return False
    
    def clear_pattern(self, pattern: str, cache_type: str = 'default') -> bool:
        """Remove todas as chaves que correspondem ao padrão"""
        try:
            cache_instance = getattr(self, f'{cache_type}_cache', self.default_cache)
            cache_instance.delete_pattern(f"*{pattern}*")
            return True
        except Exception as e:
            logger.error(f"Erro ao limpar padrão {pattern}: {e}")
            return False
    
    # Métodos específicos para diferentes tipos de dados
    
    def cache_employee_data(self, employee_id: int, data: Dict) -> str:
        """Cache dados do funcionário"""
        key = self._generate_key('employee', employee_id)
        timeout = self.timeouts.get('employee_data', 300)
        self.set(key, data, timeout)
        return key
    
    def get_employee_data(self, employee_id: int) -> Optional[Dict]:
        """Recupera dados do funcionário do cache"""
        key = self._generate_key('employee', employee_id)
        return self.get(key)
    
    def cache_payroll_calculation(self, employee_id: int, period_id: int, 
                                 calculation: Dict) -> str:
        """Cache cálculo de folha de pagamento"""
        key = self._generate_key('payroll', employee_id, period_id)
        timeout = self.timeouts.get('payroll_calculations', 1800)
        self.set(key, calculation, timeout)
        return key
    
    def get_payroll_calculation(self, employee_id: int, period_id: int) -> Optional[Dict]:
        """Recupera cálculo de folha do cache"""
        key = self._generate_key('payroll', employee_id, period_id)
        return self.get(key)
    
    def cache_report(self, report_type: str, filters: Dict, data: Any) -> str:
        """Cache relatório"""
        key = self._generate_key('report', report_type, **filters)
        timeout = self.timeouts.get('reports', 3600)
        self.set(key, data, timeout, 'reports')
        return key
    
    def get_report(self, report_type: str, filters: Dict) -> Any:
        """Recupera relatório do cache"""
        key = self._generate_key('report', report_type, **filters)
        return self.get(key, 'reports')
    
    def cache_dashboard_stats(self, user_id: int, stats: Dict) -> str:
        """Cache estatísticas do dashboard"""
        key = self._generate_key('dashboard', user_id)
        timeout = self.timeouts.get('dashboard_stats', 600)
        self.set(key, stats, timeout)
        return key
    
    def get_dashboard_stats(self, user_id: int) -> Optional[Dict]:
        """Recupera estatísticas do dashboard do cache"""
        key = self._generate_key('dashboard', user_id)
        return self.get(key)
    
    def cache_user_permissions(self, user_id: int, permissions: List[str]) -> str:
        """Cache permissões do usuário"""
        key = self._generate_key('permissions', user_id)
        timeout = self.timeouts.get('user_permissions', 900)
        self.set(key, permissions, timeout)
        return key
    
    def get_user_permissions(self, user_id: int) -> Optional[List[str]]:
        """Recupera permissões do usuário do cache"""
        key = self._generate_key('permissions', user_id)
        return self.get(key)
    
    def invalidate_employee_cache(self, employee_id: int):
        """Invalida todo cache relacionado a um funcionário"""
        patterns = [
            f'employee:{employee_id}',
            f'payroll:{employee_id}',
            f'dashboard:{employee_id}',
        ]
        for pattern in patterns:
            self.clear_pattern(pattern)
    
    def invalidate_payroll_cache(self, period_id: int):
        """Invalida cache de folha de pagamento para um período"""
        self.clear_pattern(f'payroll:*:{period_id}')
    
    def invalidate_reports_cache(self):
        """Invalida todos os relatórios em cache"""
        self.clear_pattern('report', 'reports')


# Instância global do serviço de cache
cache_service = CacheService()


def cache_result(timeout: int = 300, cache_type: str = 'default', 
                key_prefix: str = ''):
    """
    Decorator para cache automático de resultados de funções
    
    Args:
        timeout: Tempo de expiração em segundos
        cache_type: Tipo de cache a usar
        key_prefix: Prefixo para a chave do cache
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Gera chave baseada na função e parâmetros
            func_name = f"{func.__module__}.{func.__name__}"
            key = cache_service._generate_key(
                key_prefix or func_name, *args, **kwargs
            )
            
            # Tenta recuperar do cache
            result = cache_service.get(key, cache_type)
            if result is not None:
                logger.debug(f"Cache hit para {key}")
                return result
            
            # Executa função e armazena resultado
            result = func(*args, **kwargs)
            cache_service.set(key, result, timeout, cache_type)
            logger.debug(f"Cache miss para {key}, resultado armazenado")
            
            return result
        return wrapper
    return decorator


def cache_queryset(queryset: QuerySet, key: str, timeout: int = 300) -> List[Dict]:
    """
    Cache otimizado para QuerySets do Django
    
    Args:
        queryset: QuerySet a ser cacheado
        key: Chave do cache
        timeout: Tempo de expiração
    
    Returns:
        Lista de dicionários com os dados
    """
    cached_data = cache_service.get(key)
    if cached_data is not None:
        return cached_data
    
    # Serializa QuerySet para JSON
    data = json.loads(serialize('json', queryset))
    cache_service.set(key, data, timeout)
    
    return data