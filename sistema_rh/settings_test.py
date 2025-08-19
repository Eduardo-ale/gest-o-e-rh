"""
Configurações específicas para testes
"""
import os
from .settings import *

# Desabilita middleware de autorização nos testes
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'authentication.middleware.AuditMiddleware',
    # 'authentication.middleware.AuthorizationMiddleware',  # Desabilitado para testes
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Banco de dados para testes
if os.environ.get('DATABASE_URL'):
    # Usa PostgreSQL no CI/CD
    import dj_database_url
    DATABASES = {
        'default': dj_database_url.parse(os.environ.get('DATABASE_URL'))
    }
else:
    # Usa SQLite em arquivo para testes locais
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Configurações de cache para testes
if os.environ.get('REDIS_URL'):
    CACHES = {
        'default': {
            'BACKEND': 'django_redis.cache.RedisCache',
            'LOCATION': os.environ.get('REDIS_URL'),
            'OPTIONS': {
                'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            }
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        }
    }

# Acelera testes desabilitando migrações desnecessárias
class DisableMigrations:
    def __contains__(self, item):
        return True
    
    def __getitem__(self, item):
        return None

if not os.environ.get('KEEP_MIGRATIONS'):
    MIGRATION_MODULES = DisableMigrations()

# Configurações de logging para testes
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'null': {
            'class': 'logging.NullHandler',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['null'],
            'level': 'INFO',
        },
        'sistema_rh': {
            'handlers': ['console'] if os.environ.get('VERBOSE_TESTS') else ['null'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
    'root': {
        'handlers': ['null'],
    },
}

# Configurações de email para testes
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

# Configurações de arquivos estáticos para testes
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles_test')
MEDIA_ROOT = os.path.join(BASE_DIR, 'media_test')

# Configurações de segurança relaxadas para testes
SECRET_KEY = os.environ.get('SECRET_KEY', 'test-secret-key-not-for-production')
DEBUG = os.environ.get('DEBUG', 'True').lower() == 'true'
ALLOWED_HOSTS = ['*']

# Desabilita CSRF para testes de API
if not os.environ.get('ENABLE_CSRF_TESTS'):
    MIDDLEWARE = [m for m in MIDDLEWARE if 'CsrfViewMiddleware' not in m]

# Configurações de teste específicas
TEST_RUNNER = 'django.test.runner.DiscoverRunner'
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',  # Mais rápido para testes
]

# Desabilita compressão de arquivos estáticos
COMPRESS_ENABLED = False
COMPRESS_OFFLINE = False

# Configurações do Celery para testes
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Configurações de timezone
USE_TZ = True
TIME_ZONE = 'America/Sao_Paulo'

# Configurações específicas para diferentes tipos de teste
if os.environ.get('TEST_TYPE') == 'performance':
    # Para testes de performance, usa configurações mais próximas da produção
    PASSWORD_HASHERS = [
        'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    ]
    CELERY_TASK_ALWAYS_EAGER = False

# Configurações para testes E2E
if os.environ.get('TEST_TYPE') == 'e2e':
    DEBUG = True
    ALLOWED_HOSTS = ['*']
    
    # Configurações específicas para Selenium
    SELENIUM_WEBDRIVER = 'chrome'
    SELENIUM_HEADLESS = os.environ.get('SELENIUM_HEADLESS', 'True').lower() == 'true'

# Configurações de integração externa para testes
EXTERNAL_API_TIMEOUT = 5  # Timeout reduzido para testes
MOCK_EXTERNAL_APIS = os.environ.get('MOCK_EXTERNAL_APIS', 'True').lower() == 'true'

# Configurações de backup para testes
BACKUP_ENABLED = False
AUDIT_LOG_ENABLED = True

# Configurações de performance para testes
PERFORMANCE_MONITORING = os.environ.get('PERFORMANCE_MONITORING', 'False').lower() == 'true'