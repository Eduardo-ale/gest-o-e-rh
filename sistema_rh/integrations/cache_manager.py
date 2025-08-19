"""
Gerenciador de cache para integrações externas
"""
import json
import hashlib
import logging
from typing import Any, Optional, Dict, Callable
from datetime import datetime, timedelta
from django.core.cache import cache
from django.conf import settings
from functools import wraps

logger = logging.getLogger(__name__)


class IntegrationCacheManager:
    """Gerenciador de cache para integrações externas"""
    
    def __init__(self):
        self.default_timeout = getattr(settings, 'INTEGRATION_CACHE_TIMEOUT', 3600)  # 1 hora
        self.cache_prefix = 'integration_cache'
    
    def get_cache_key(self, integration: str, method: str, params: Dict) -> str:
        """
        Gera chave de cache baseada nos parâmetros
        
        Args:
            integration: Nome da integração (banking, esocial, etc.)
            method: Método chamado
            params: Parâmetros da chamada
            
        Returns:
            Chave de cache única
        """
        # Criar hash dos parâmetros para garantir unicidade
        params_str = json.dumps(params, sort_keys=True, default=str)
        params_hash = hashlib.md5(params_str.encode()).hexdigest()
        
        return f"{self.cache_prefix}:{integration}:{method}:{params_hash}"
    
    def get(self, integration: str, method: str, params: Dict) -> Optional[Any]:
        """
        Obtém valor do cache
        
        Args:
            integration: Nome da integração
            method: Método chamado
            params: Parâmetros da chamada
            
        Returns:
            Valor em cache ou None se não encontrado
        """
        cache_key = self.get_cache_key(integration, method, params)
        cached_value = cache.get(cache_key)
        
        if cached_value is not None:
            logger.info(f"Cache hit: {cache_key}")
            return cached_value
        
        logger.debug(f"Cache miss: {cache_key}")
        return None
    
    def set(self, integration: str, method: str, params: Dict, value: Any, 
            timeout: Optional[int] = None) -> None:
        """
        Armazena valor no cache
        
        Args:
            integration: Nome da integração
            method: Método chamado
            params: Parâmetros da chamada
            value: Valor a ser armazenado
            timeout: Tempo de expiração em segundos
        """
        cache_key = self.get_cache_key(integration, method, params)
        timeout = timeout or self.default_timeout
        
        try:
            cache.set(cache_key, value, timeout)
            logger.info(f"Cache set: {cache_key} (timeout: {timeout}s)")
        except Exception as e:
            logger.error(f"Erro ao definir cache: {str(e)}")
    
    def delete(self, integration: str, method: str, params: Dict) -> None:
        """
        Remove valor do cache
        
        Args:
            integration: Nome da integração
            method: Método chamado
            params: Parâmetros da chamada
        """
        cache_key = self.get_cache_key(integration, method, params)
        cache.delete(cache_key)
        logger.info(f"Cache deleted: {cache_key}")
    
    def clear_integration_cache(self, integration: str) -> None:
        """
        Limpa todo o cache de uma integração
        
        Args:
            integration: Nome da integração
        """
        # Django não tem método nativo para deletar por padrão
        # Implementação simplificada - em produção usar Redis diretamente
        pattern = f"{self.cache_prefix}:{integration}:*"
        logger.info(f"Limpando cache da integração: {integration}")
        
        # Marcar para limpeza (implementação específica do cache backend)
        cache.set(f"clear_cache_{integration}", True, 60)
    
    def get_cache_stats(self) -> Dict:
        """
        Obtém estatísticas do cache
        
        Returns:
            Dict com estatísticas do cache
        """
        # Implementação simplificada - em produção coletar métricas reais
        stats = {
            'total_keys': 0,
            'hit_rate': 0.0,
            'miss_rate': 0.0,
            'memory_usage': 0,
            'integrations': {}
        }
        
        return stats


# Instância global do gerenciador de cache
cache_manager = IntegrationCacheManager()


def cached_integration_call(integration: str, timeout: Optional[int] = None, 
                          cache_key_params: Optional[list] = None):
    """
    Decorator para cache automático de chamadas de integração
    
    Args:
        integration: Nome da integração
        timeout: Tempo de cache em segundos
        cache_key_params: Lista de parâmetros a incluir na chave de cache
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Extrair parâmetros para chave de cache
            if cache_key_params:
                cache_params = {
                    param: kwargs.get(param) 
                    for param in cache_key_params 
                    if param in kwargs
                }
            else:
                cache_params = kwargs.copy()
            
            # Tentar obter do cache
            try:
                cached_result = cache_manager.get(integration, func.__name__, cache_params)
                if cached_result is not None:
                    return cached_result
            except Exception as e:
                logger.warning(f"Erro ao acessar cache: {str(e)}")
            
            # Executar função e armazenar resultado
            try:
                result = func(*args, **kwargs)
                try:
                    cache_manager.set(integration, func.__name__, cache_params, result, timeout)
                except Exception as e:
                    logger.warning(f"Erro ao armazenar no cache: {str(e)}")
                return result
            except Exception as e:
                logger.error(f"Erro na função {func.__name__}: {str(e)}")
                raise
        
        return wrapper
    return decorator


class CacheWarmer:
    """Aquecedor de cache para dados frequentemente acessados"""
    
    def __init__(self):
        self.cache_manager = cache_manager
    
    def warm_banking_cache(self):
        """Aquece cache de dados bancários"""
        try:
            # Import local para evitar circular imports
            import importlib
            banking_module = importlib.import_module('sistema_rh.integrations.banking_client')
            BankingAPIClient = banking_module.BankingAPIClient
            
            client = BankingAPIClient()
            
            # Pré-carregar lista de bancos
            logger.info("Aquecendo cache: lista de bancos")
            banks = client.get_bank_list()
            
            # Pré-carregar taxas de câmbio
            logger.info("Aquecendo cache: taxas de câmbio")
            rates = client.get_exchange_rates()
            
            logger.info("Cache bancário aquecido com sucesso")
            
        except Exception as e:
            logger.error(f"Erro ao aquecer cache bancário: {str(e)}")
    
    def warm_government_cache(self):
        """Aquece cache de dados governamentais"""
        try:
            # Pré-carregar dados que não mudam frequentemente
            logger.info("Aquecendo cache governamental")
            
            # Em produção, carregar códigos de categoria, tabelas de referência, etc.
            
            logger.info("Cache governamental aquecido com sucesso")
            
        except Exception as e:
            logger.error(f"Erro ao aquecer cache governamental: {str(e)}")
    
    def warm_all_caches(self):
        """Aquece todos os caches"""
        logger.info("Iniciando aquecimento de todos os caches")
        
        self.warm_banking_cache()
        self.warm_government_cache()
        
        logger.info("Aquecimento de cache concluído")


class CacheInvalidator:
    """Invalidador de cache baseado em eventos"""
    
    def __init__(self):
        self.cache_manager = cache_manager
    
    def invalidate_employee_cache(self, employee_id: str):
        """
        Invalida cache relacionado a um funcionário
        
        Args:
            employee_id: ID do funcionário
        """
        # Invalidar validações bancárias do funcionário
        logger.info(f"Invalidando cache do funcionário: {employee_id}")
        
        # Em produção, implementar lógica específica de invalidação
        
    def invalidate_payroll_cache(self, period: str):
        """
        Invalida cache relacionado a um período de folha
        
        Args:
            period: Período da folha (YYYY-MM)
        """
        logger.info(f"Invalidando cache da folha: {period}")
        
        # Invalidar dados de eSocial do período
        # Em produção, implementar lógica específica
    
    def invalidate_on_configuration_change(self):
        """Invalida cache quando configurações mudam"""
        logger.info("Invalidando cache por mudança de configuração")
        
        # Limpar cache de todas as integrações
        for integration in ['banking', 'esocial', 'receita']:
            self.cache_manager.clear_integration_cache(integration)


class SmartCacheStrategy:
    """Estratégia inteligente de cache baseada em padrões de uso"""
    
    def __init__(self):
        self.usage_stats = {}
    
    def get_optimal_timeout(self, integration: str, method: str) -> int:
        """
        Calcula timeout ótimo baseado no padrão de uso
        
        Args:
            integration: Nome da integração
            method: Método chamado
            
        Returns:
            Timeout em segundos
        """
        # Timeouts baseados na natureza dos dados
        timeout_map = {
            'banking': {
                'get_bank_list': 86400,      # 24 horas - dados estáticos
                'validate_bank_account': 3600, # 1 hora - validações
                'get_exchange_rates': 1800,   # 30 minutos - dados dinâmicos
                'validate_pix_key': 3600     # 1 hora - validações
            },
            'esocial': {
                'get_event_status': 300,     # 5 minutos - status dinâmico
                'send_employee_admission': 0, # Não cachear envios
                'send_payroll_data': 0       # Não cachear envios
            },
            'receita': {
                'validate_cpf': 86400,       # 24 horas - dados estáticos
                'validate_cnpj': 86400       # 24 horas - dados estáticos
            }
        }
        
        return timeout_map.get(integration, {}).get(method, 3600)
    
    def should_cache(self, integration: str, method: str, params: Dict) -> bool:
        """
        Determina se uma chamada deve ser cacheada
        
        Args:
            integration: Nome da integração
            method: Método chamado
            params: Parâmetros da chamada
            
        Returns:
            True se deve cachear, False caso contrário
        """
        # Não cachear operações de escrita/envio
        write_methods = ['send_', 'create_', 'update_', 'delete_']
        if any(method.startswith(prefix) for prefix in write_methods):
            return False
        
        # Não cachear consultas com dados sensíveis em tempo real
        sensitive_methods = ['get_current_balance', 'get_real_time_status']
        if method in sensitive_methods:
            return False
        
        return True
    
    def record_cache_usage(self, integration: str, method: str, hit: bool):
        """
        Registra uso do cache para análise
        
        Args:
            integration: Nome da integração
            method: Método chamado
            hit: Se foi cache hit ou miss
        """
        key = f"{integration}:{method}"
        
        if key not in self.usage_stats:
            self.usage_stats[key] = {'hits': 0, 'misses': 0, 'total': 0}
        
        if hit:
            self.usage_stats[key]['hits'] += 1
        else:
            self.usage_stats[key]['misses'] += 1
        
        self.usage_stats[key]['total'] += 1
    
    def get_cache_efficiency_report(self) -> Dict:
        """
        Gera relatório de eficiência do cache
        
        Returns:
            Dict com estatísticas de eficiência
        """
        report = {
            'overall_hit_rate': 0.0,
            'methods': {},
            'recommendations': []
        }
        
        total_hits = 0
        total_requests = 0
        
        for key, stats in self.usage_stats.items():
            hit_rate = stats['hits'] / stats['total'] if stats['total'] > 0 else 0
            
            report['methods'][key] = {
                'hit_rate': hit_rate,
                'total_requests': stats['total'],
                'hits': stats['hits'],
                'misses': stats['misses']
            }
            
            total_hits += stats['hits']
            total_requests += stats['total']
            
            # Gerar recomendações
            if hit_rate < 0.5 and stats['total'] > 100:
                report['recommendations'].append(
                    f"Baixa eficiência de cache para {key}: {hit_rate:.1%} - "
                    f"considerar aumentar timeout ou revisar estratégia"
                )
        
        report['overall_hit_rate'] = total_hits / total_requests if total_requests > 0 else 0
        
        return report


# Instâncias globais
cache_warmer = CacheWarmer()
cache_invalidator = CacheInvalidator()
smart_cache = SmartCacheStrategy()