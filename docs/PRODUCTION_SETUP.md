# Configuração de Produção - Sistema RH

## Visão Geral

Este documento descreve a configuração completa do ambiente de produção para o Sistema RH, incluindo containerização, proxy reverso, monitoramento e deploy automatizado.

## Arquitetura de Produção

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│     Nginx       │    │   Django App    │    │   PostgreSQL    │
│  (Proxy/SSL)    │────│   (Gunicorn)    │────│   (Database)    │
│   Port 80/443   │    │   Port 8000     │    │   Port 5432     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │              ┌─────────────────┐              │
         │              │     Redis       │              │
         └──────────────│   (Cache)       │──────────────┘
                        │   Port 6379     │
                        └─────────────────┘
                                 │
                    ┌─────────────────┐    ┌─────────────────┐
                    │   Prometheus    │    │    Grafana      │
                    │ (Monitoring)    │────│  (Dashboard)    │
                    │   Port 9090     │    │   Port 3000     │
                    └─────────────────┘    └─────────────────┘
```

## Componentes Implementados

### 1. Containerização (Docker)

**Arquivos criados:**
- `Dockerfile` - Imagem principal da aplicação
- `docker-compose.yml` - Orquestração de serviços
- `requirements-prod.txt` - Dependências de produção

**Serviços configurados:**
- **web**: Aplicação Django com Gunicorn
- **db**: PostgreSQL 15 com health checks
- **redis**: Cache e broker para Celery
- **nginx**: Proxy reverso com SSL
- **celery**: Worker para tarefas assíncronas
- **celery-beat**: Scheduler para tarefas periódicas
- **prometheus**: Coleta de métricas
- **grafana**: Dashboard de monitoramento

### 2. Servidor WSGI (Gunicorn)

**Arquivo:** `gunicorn.conf.py`

**Configurações:**
- Workers baseados em CPU (2 * cores + 1)
- Timeout de 30 segundos
- Logging estruturado
- Restart automático de workers
- Bind em 0.0.0.0:8000

### 3. Proxy Reverso (Nginx)

**Arquivos:**
- `nginx/nginx.conf` - Configuração principal
- `nginx/sites-available/sistema-rh.conf` - Site específico

**Funcionalidades:**
- SSL/TLS com redirecionamento HTTP→HTTPS
- Compressão gzip
- Rate limiting para APIs
- Serving de arquivos estáticos
- Headers de segurança
- Health checks

### 4. SSL/TLS

**Script:** `scripts/setup-ssl.sh`

**Suporte para:**
- Certificados Let's Encrypt (produção)
- Certificados auto-assinados (desenvolvimento)
- Renovação automática
- Configuração de segurança TLS

### 5. Monitoramento

**Prometheus (`monitoring/prometheus.yml`):**
- Coleta métricas da aplicação Django
- Monitoramento de PostgreSQL e Redis
- Métricas de sistema e Nginx
- Alertas configurados

**Grafana:**
- Dashboard personalizado para Sistema RH
- Visualização de métricas em tempo real
- Alertas visuais
- Datasource Prometheus configurado

**Alertas (`monitoring/alert_rules.yml`):**
- Alto uso de CPU/memória
- Aplicação indisponível
- Banco de dados offline
- Alto tempo de resposta
- Taxa de erro elevada

### 6. Scripts de Deploy

**`scripts/deploy.sh`:**
- Deploy automatizado completo
- Backup antes do deploy
- Verificação de saúde
- Rollback em caso de falha

**`scripts/backup.sh`:**
- Backup completo (DB + arquivos)
- Compressão e arquivamento
- Retenção automática de backups

**`scripts/smoke-tests.sh`:**
- Testes de saúde pós-deploy
- Verificação de endpoints
- Validação de serviços

### 7. Health Checks

**Arquivo:** `sistema_rh/health_views.py`

**Endpoints:**
- `/health/` - Saúde geral da aplicação
- `/health/ready/` - Readiness check
- `/health/live/` - Liveness check

**Verificações:**
- Conectividade com banco de dados
- Status do cache Redis
- Espaço em disco
- Migrações aplicadas
- Arquivos estáticos coletados

### 8. CI/CD

**Arquivo:** `.github/workflows/deploy.yml`

**Pipeline:**
- Testes automatizados
- Verificações de segurança
- Build de imagens Docker
- Deploy para staging/produção
- Verificação pós-deploy

## Configurações de Segurança

### Headers de Segurança
- X-Frame-Options: DENY
- X-Content-Type-Options: nosniff
- X-XSS-Protection: 1; mode=block
- Strict-Transport-Security
- Content Security Policy

### Rate Limiting
- API endpoints: 10 req/s
- Login endpoint: 5 req/m
- Burst protection configurado

### SSL/TLS
- TLS 1.2+ apenas
- Ciphers seguros
- HSTS habilitado
- Redirecionamento HTTP→HTTPS

## Comandos de Gerenciamento

### Deploy
```bash
make prod-deploy          # Deploy completo
make prod-build           # Build apenas
make prod-status          # Status dos serviços
```

### Monitoramento
```bash
make prod-logs            # Logs da aplicação
make health-check         # Verificar saúde
make monitoring-up        # Iniciar monitoramento
```

### Manutenção
```bash
make backup               # Criar backup
make ssl-setup            # Configurar SSL
make docker-clean         # Limpeza
```

## Variáveis de Ambiente

**Obrigatórias:**
- `SECRET_KEY` - Chave secreta Django
- `DB_PASSWORD` - Senha do banco
- `ALLOWED_HOSTS` - Hosts permitidos

**Opcionais:**
- `SENTRY_DSN` - Monitoramento de erros
- `EMAIL_*` - Configurações de email
- `SSL_*` - Configurações SSL

## Requisitos de Sistema

**Mínimos:**
- 4GB RAM
- 20GB espaço em disco
- 2 CPU cores
- Docker 20.10+
- Docker Compose 2.0+

**Recomendados:**
- 8GB RAM
- 50GB espaço em disco
- 4 CPU cores
- SSD storage

## Portas Utilizadas

- **80**: HTTP (redireciona para HTTPS)
- **443**: HTTPS (aplicação principal)
- **3000**: Grafana dashboard
- **9090**: Prometheus metrics
- **5432**: PostgreSQL (interno)
- **6379**: Redis (interno)
- **8000**: Django app (interno)

## Backup e Recuperação

### Backup Automático
- Executado via `scripts/backup.sh`
- Inclui banco de dados, arquivos e configurações
- Retenção de 30 dias
- Compressão ZIP

### Recuperação
1. Restaurar banco: `psql < backup.sql`
2. Restaurar arquivos: `tar -xzf media.tar.gz`
3. Reiniciar serviços: `make docker-up`

## Troubleshooting

### Logs Importantes
- `/app/logs/sistema_rh.log` - Aplicação
- `/var/log/nginx/` - Nginx
- `/var/log/gunicorn/` - Gunicorn

### Comandos de Debug
```bash
docker-compose logs -f web    # Logs da aplicação
docker-compose exec web bash # Shell do container
make db-shell                 # Shell do banco
```

## Próximos Passos

1. Configurar domínio e DNS
2. Executar `make prod-deploy`
3. Configurar monitoramento
4. Testar backup/restore
5. Configurar alertas
6. Documentar procedimentos operacionais