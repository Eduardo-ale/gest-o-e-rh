# Guia de Deploy - Sistema RH

Este documento descreve como fazer o deploy do Sistema RH em ambiente de produção.

## Pré-requisitos

- Docker e Docker Compose instalados
- Servidor com pelo menos 4GB RAM e 20GB de espaço em disco
- Domínio configurado (opcional, para SSL)
- Acesso SSH ao servidor

## Configuração Inicial

### 1. Clonar o repositório

```bash
git clone <repository-url>
cd sistema-rh
```

### 2. Configurar variáveis de ambiente

```bash
cp .env.example .env
```

Edite o arquivo `.env` com suas configurações:

```bash
# Configurações obrigatórias
SECRET_KEY=sua-chave-secreta-aqui
DB_PASSWORD=senha-segura-do-banco
ALLOWED_HOSTS=seu-dominio.com,localhost

# Configurações de email
EMAIL_HOST=smtp.gmail.com
EMAIL_HOST_USER=seu-email@gmail.com
EMAIL_HOST_PASSWORD=sua-senha-de-app

# Configurações SSL (produção)
ENVIRONMENT=production
SSL_DOMAIN=seu-dominio.com
SSL_EMAIL=admin@seu-dominio.com
```

### 3. Configurar SSL (Produção)

Para ambiente de produção com domínio real:

```bash
make ssl-setup
```

Para desenvolvimento (certificado auto-assinado):

```bash
ENVIRONMENT=development make ssl-setup
```

## Deploy

### Deploy Completo

```bash
make prod-deploy
```

Este comando irá:
1. Criar backup do sistema atual
2. Construir novas imagens Docker
3. Configurar SSL
4. Iniciar todos os serviços
5. Executar testes de fumaça

### Deploy Manual (Passo a Passo)

```bash
# 1. Backup
make backup

# 2. Construir imagens
make prod-build

# 3. Iniciar serviços
make docker-up

# 4. Verificar saúde
make health-check
```

## Monitoramento

### Acessar Dashboards

- **Sistema RH**: https://seu-dominio.com
- **Grafana**: http://seu-dominio.com:3000 (admin/admin123)
- **Prometheus**: http://seu-dominio.com:9090

### Verificar Status dos Serviços

```bash
make prod-status
```

### Ver Logs

```bash
# Logs da aplicação
make logs-web

# Logs do banco
make logs-db

# Logs do Nginx
make logs-nginx

# Todos os logs
make docker-logs
```

## Manutenção

### Backup

```bash
# Criar backup manual
make backup

# Backups são salvos em: backups/backup_completo_TIMESTAMP.zip
```

### Restaurar Backup

```bash
# Parar serviços
make docker-down

# Restaurar banco de dados
docker-compose exec db psql -U sistema_rh_user -d sistema_rh < backups/database_TIMESTAMP.sql

# Restaurar arquivos
unzip backups/backup_completo_TIMESTAMP.zip
tar -xzf media_TIMESTAMP.tar.gz

# Reiniciar serviços
make docker-up
```

### Atualizações

```bash
# Atualizar código
git pull origin main

# Executar migrações
make migrate-prod

# Coletar arquivos estáticos
make collectstatic-prod

# Reiniciar serviços
docker-compose restart web
```

### Limpeza

```bash
# Limpar containers e imagens antigas
make docker-clean

# Limpar logs antigos
find logs/ -name "*.log" -mtime +30 -delete
```

## Troubleshooting

### Serviço não inicia

```bash
# Verificar logs
make docker-logs

# Verificar configuração
docker-compose config

# Reiniciar serviço específico
docker-compose restart web
```

### Banco de dados com problemas

```bash
# Acessar shell do banco
make db-shell

# Verificar conexões
SELECT * FROM pg_stat_activity;

# Verificar espaço em disco
df -h
```

### Performance baixa

```bash
# Verificar uso de recursos
docker stats

# Verificar métricas no Grafana
# http://seu-dominio.com:3000

# Otimizar banco de dados
docker-compose exec web python manage.py optimize_database
```

### SSL não funciona

```bash
# Verificar certificados
ls -la nginx/ssl/

# Reconfigurar SSL
make ssl-setup

# Verificar configuração do Nginx
docker-compose exec nginx nginx -t
```

## Segurança

### Configurações Recomendadas

1. **Firewall**: Abrir apenas portas 80, 443 e SSH
2. **SSH**: Usar chaves SSH, desabilitar login root
3. **Backup**: Configurar backup automático
4. **Monitoramento**: Configurar alertas no Grafana
5. **Logs**: Configurar rotação de logs

### Comandos de Segurança

```bash
# Verificar portas abertas
netstat -tlnp

# Verificar logs de acesso
tail -f logs/nginx_access.log

# Verificar tentativas de login
grep "authentication" logs/sistema_rh.log
```

## Comandos Úteis

```bash
# Status completo
make prod-status

# Logs em tempo real
make docker-logs

# Shell da aplicação
docker-compose exec web python manage.py shell

# Executar comando Django
docker-compose exec web python manage.py <comando>

# Acessar container
docker-compose exec web bash
```

## Suporte

Para problemas ou dúvidas:

1. Verificar logs: `make docker-logs`
2. Verificar saúde: `make health-check`
3. Consultar documentação técnica
4. Contatar equipe de desenvolvimento