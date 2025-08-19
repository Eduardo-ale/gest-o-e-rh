# Views para health check do Sistema RH
from django.http import JsonResponse
from django.db import connection
from django.core.cache import cache
from django.conf import settings
import redis
import time
import os

def health_check(request):
    """
    Endpoint de health check para verificar saúde da aplicação
    """
    health_status = {
        'status': 'healthy',
        'timestamp': time.time(),
        'version': getattr(settings, 'VERSION', '1.0.0'),
        'environment': getattr(settings, 'ENVIRONMENT', 'development'),
        'checks': {}
    }
    
    # Verificar banco de dados
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        health_status['checks']['database'] = {'status': 'healthy'}
    except Exception as e:
        health_status['checks']['database'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
        health_status['status'] = 'unhealthy'
    
    # Verificar Redis/Cache
    try:
        cache.set('health_check', 'ok', 30)
        cache_value = cache.get('health_check')
        if cache_value == 'ok':
            health_status['checks']['cache'] = {'status': 'healthy'}
        else:
            raise Exception("Cache test failed")
    except Exception as e:
        health_status['checks']['cache'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
        health_status['status'] = 'unhealthy'
    
    # Verificar espaço em disco
    try:
        disk_usage = os.statvfs('/')
        free_space = disk_usage.f_bavail * disk_usage.f_frsize
        total_space = disk_usage.f_blocks * disk_usage.f_frsize
        free_percent = (free_space / total_space) * 100
        
        if free_percent > 10:  # Mais de 10% livre
            health_status['checks']['disk'] = {
                'status': 'healthy',
                'free_percent': round(free_percent, 2)
            }
        else:
            health_status['checks']['disk'] = {
                'status': 'warning',
                'free_percent': round(free_percent, 2),
                'message': 'Low disk space'
            }
    except Exception as e:
        health_status['checks']['disk'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
    
    # Determinar status HTTP baseado na saúde geral
    status_code = 200 if health_status['status'] == 'healthy' else 503
    
    return JsonResponse(health_status, status=status_code)

def readiness_check(request):
    """
    Endpoint de readiness para verificar se aplicação está pronta
    """
    readiness_status = {
        'status': 'ready',
        'timestamp': time.time(),
        'checks': {}
    }
    
    # Verificar se migrações foram aplicadas
    try:
        from django.db.migrations.executor import MigrationExecutor
        executor = MigrationExecutor(connection)
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
        
        if plan:
            readiness_status['checks']['migrations'] = {
                'status': 'not_ready',
                'pending_migrations': len(plan)
            }
            readiness_status['status'] = 'not_ready'
        else:
            readiness_status['checks']['migrations'] = {'status': 'ready'}
    except Exception as e:
        readiness_status['checks']['migrations'] = {
            'status': 'error',
            'error': str(e)
        }
        readiness_status['status'] = 'not_ready'
    
    # Verificar se arquivos estáticos foram coletados
    try:
        static_root = getattr(settings, 'STATIC_ROOT', None)
        if static_root and os.path.exists(static_root):
            readiness_status['checks']['static_files'] = {'status': 'ready'}
        else:
            readiness_status['checks']['static_files'] = {
                'status': 'not_ready',
                'message': 'Static files not collected'
            }
            readiness_status['status'] = 'not_ready'
    except Exception as e:
        readiness_status['checks']['static_files'] = {
            'status': 'error',
            'error': str(e)
        }
    
    status_code = 200 if readiness_status['status'] == 'ready' else 503
    
    return JsonResponse(readiness_status, status=status_code)

def liveness_check(request):
    """
    Endpoint de liveness para verificar se aplicação está viva
    """
    return JsonResponse({
        'status': 'alive',
        'timestamp': time.time()
    })