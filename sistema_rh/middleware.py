"""
Middleware para monitoramento de performance
"""
import time
import logging
from django.db import connection
from django.conf import settings
from django.utils.deprecation import MiddlewareMixin
from sistema_rh.cache_service import cache_service

logger = logging.getLogger(__name__)


class PerformanceMonitoringMiddleware(MiddlewareMixin):
    """Middleware para monitoramento de performance das requests"""
    
    def process_request(self, request):
        """Inicia monitoramento da request"""
        request._performance_start_time = time.time()
        request._performance_initial_queries = len(connection.queries)
        return None
    
    def process_response(self, request, response):
        """Finaliza monitoramento e registra métricas"""
        if not hasattr(request, '_performance_start_time'):
            return response
        
        # Calcula métricas
        total_time = time.time() - request._performance_start_time
        query_count = len(connection.queries) - request._performance_initial_queries
        
        # Adiciona headers de performance (apenas em DEBUG)
        if settings.DEBUG:
            response['X-Response-Time'] = f'{total_time:.3f}s'
            response['X-Query-Count'] = str(query_count)
        
        # Log de requests lentas
        if total_time > 2.0:  # Mais de 2 segundos
            logger.warning(
                f'Slow request: {request.method} {request.path} - '
                f'{total_time:.3f}s, {query_count} queries'
            )
        
        # Log de muitas queries
        if query_count > 20:
            logger.warning(
                f'High query count: {request.method} {request.path} - '
                f'{query_count} queries, {total_time:.3f}s'
            )
        
        # Armazena métricas no cache para dashboard
        self._store_performance_metrics(request, total_time, query_count)
        
        return response
    
    def _store_performance_metrics(self, request, response_time, query_count):
        """Armazena métricas de performance no cache"""
        try:
            metrics_key = 'performance_metrics'
            current_metrics = cache_service.get(metrics_key) or []
            
            # Adiciona nova métrica
            metric = {
                'timestamp': time.time(),
                'path': request.path,
                'method': request.method,
                'response_time': response_time,
                'query_count': query_count,
                'user_id': getattr(request.user, 'id', None) if hasattr(request, 'user') else None,
            }
            
            current_metrics.append(metric)
            
            # Mantém apenas as últimas 1000 métricas
            if len(current_metrics) > 1000:
                current_metrics = current_metrics[-1000:]
            
            cache_service.set(metrics_key, current_metrics, 3600)  # 1 hora
            
        except Exception as e:
            logger.error(f'Erro ao armazenar métricas de performance: {e}')


class CacheHeadersMiddleware(MiddlewareMixin):
    """Middleware para adicionar headers de cache otimizados"""
    
    def process_response(self, request, response):
        """Adiciona headers de cache baseado no tipo de conteúdo"""
        
        # Headers para arquivos estáticos
        if request.path.startswith('/static/'):
            response['Cache-Control'] = 'public, max-age=31536000'  # 1 ano
            response['Expires'] = 'Thu, 31 Dec 2025 23:59:59 GMT'
            return response
        
        # Headers para API endpoints
        if request.path.startswith('/api/'):
            if request.method == 'GET':
                # Cache curto para dados que mudam frequentemente
                if any(keyword in request.path for keyword in ['dashboard', 'stats']):
                    response['Cache-Control'] = 'private, max-age=300'  # 5 minutos
                # Cache médio para dados menos dinâmicos
                elif any(keyword in request.path for keyword in ['employees', 'reports']):
                    response['Cache-Control'] = 'private, max-age=900'  # 15 minutos
                # Sem cache para dados sensíveis
                else:
                    response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            else:
                # Nunca cachear POST, PUT, DELETE
                response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        
        return response


class CompressionMiddleware(MiddlewareMixin):
    """Middleware para compressão de respostas"""
    
    def process_response(self, request, response):
        """Adiciona headers para compressão"""
        
        # Verifica se o cliente aceita compressão
        accept_encoding = request.META.get('HTTP_ACCEPT_ENCODING', '')
        
        if 'gzip' in accept_encoding:
            # Adiciona header Vary para cache correto
            response['Vary'] = 'Accept-Encoding'
            
            # Para respostas JSON grandes, sugere compressão
            if (response.get('Content-Type', '').startswith('application/json') and 
                len(response.content) > 1024):
                response['Content-Encoding'] = 'gzip'
        
        return response


class DatabaseConnectionPoolingMiddleware(MiddlewareMixin):
    """Middleware para otimização de conexões do banco"""
    
    def process_request(self, request):
        """Otimiza conexões do banco no início da request"""
        # Força uso de conexão persistente
        if hasattr(connection, 'ensure_connection'):
            connection.ensure_connection()
        return None
    
    def process_response(self, request, response):
        """Limpa conexões desnecessárias"""
        # Em produção, mantém conexão aberta
        # Em desenvolvimento, fecha para evitar locks
        if settings.DEBUG:
            connection.close()
        
        return response