# Configuração do Gunicorn para Sistema RH
import multiprocessing
import os

# Server socket
bind = "0.0.0.0:8000"
backlog = 2048

# Worker processes
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
worker_connections = 1000
timeout = 30
keepalive = 2
max_requests = 1000
max_requests_jitter = 50

# Restart workers after this many requests, to help prevent memory leaks
preload_app = True

# Logging
accesslog = "/app/logs/gunicorn_access.log"
errorlog = "/app/logs/gunicorn_error.log"
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Process naming
proc_name = "sistema_rh_gunicorn"

# Server mechanics
daemon = False
pidfile = "/tmp/gunicorn.pid"
user = None
group = None
tmp_upload_dir = None

# SSL
keyfile = None
certfile = None

# Environment
raw_env = [
    'DJANGO_SETTINGS_MODULE=sistema_rh.settings',
]

# Hooks
def on_starting(server):
    server.log.info("Sistema RH iniciando...")

def on_reload(server):
    server.log.info("Sistema RH recarregando...")

def worker_int(worker):
    worker.log.info("Worker recebeu INT ou QUIT signal")

def pre_fork(server, worker):
    server.log.info("Worker spawned (pid: %s)", worker.pid)

def post_fork(server, worker):
    server.log.info("Worker spawned (pid: %s)", worker.pid)

def post_worker_init(worker):
    worker.log.info("Worker initialized (pid: %s)", worker.pid)

def worker_abort(worker):
    worker.log.info("Worker received SIGABRT signal")

def pre_exec(server):
    server.log.info("Forked child, re-executing.")

def when_ready(server):
    server.log.info("Sistema RH pronto para receber conexões")

def worker_exit(server, worker):
    server.log.info("Worker exited (pid: %s)", worker.pid)

def child_exit(server, worker):
    server.log.info("Child exited (pid: %s)", worker.pid)