# Guia de Instalação - Sistema de Gestão de RH

## Visão Geral

Este guia fornece instruções detalhadas para instalar o Sistema de Gestão de RH em diferentes ambientes. O sistema pode ser instalado usando Docker (recomendado) ou instalação manual.

## Requisitos do Sistema

### Requisitos Mínimos

**Hardware:**
- CPU: 2 cores, 2.0 GHz
- RAM: 4 GB
- Armazenamento: 20 GB livres
- Rede: Conexão estável com internet

**Software:**
- Sistema Operacional: Linux (Ubuntu 20.04+), Windows 10+, macOS 10.15+
- Docker 20.10+ e Docker Compose 2.0+ (instalação recomendada)
- Python 3.11+ (instalação manual)
- PostgreSQL 13+ (instalação manual)
- Redis 6.0+ (instalação manual)

### Requisitos Recomendados

**Hardware:**
- CPU: 4 cores, 3.0 GHz
- RAM: 8 GB
- Armazenamento: 50 GB SSD
- Rede: Banda larga dedicada

**Software:**
- Nginx (proxy reverso)
- SSL/TLS certificado
- Backup automatizado
- Monitoramento (Prometheus/Grafana)

## Instalação com Docker (Recomendada)

### Pré-requisitos

1. **Instalar Docker e Docker Compose**

**Ubuntu/Debian:**
```bash
# Atualizar sistema
sudo apt update && sudo apt upgrade -y

# Instalar Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Instalar Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Adicionar usuário ao grupo docker
sudo usermod -aG docker $USER
newgrp docker
```

**Windows:**
- Baixe e instale o Docker Desktop do site oficial
- Certifique-se de que o WSL2 está habilitado

**macOS:**
- Baixe e instale o Docker Desktop do site oficial

### Download do Sistema

1. **Clone o repositório:**
```bash
git clone https://github.com/sua-empresa/sistema-rh.git
cd sistema-rh
```

2. **Ou baixe o arquivo ZIP:**
```bash
wget https://github.com/sua-empresa/sistema-rh/archive/main.zip
unzip main.zip
cd sistema-rh-main
```

### Configuração

1. **Copie o arquivo de configuração:**
```bash
cp .env.example .env
```

2. **Edite as configurações no arquivo `.env`:**
```bash
nano .env
```

**Configurações principais:**
```env
# Configurações do Django
SECRET_KEY=sua_chave_secreta_muito_longa_e_aleatoria
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1,seu-dominio.com

# Configurações do Banco de Dados
DB_NAME=sistema_rh
DB_USER=rh_user
DB_PASSWORD=senha_segura_do_banco
DB_HOST=db
DB_PORT=5432

# Configurações do Redis
REDIS_URL=redis://redis:6379/0

# Configurações de Email
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=seu-email@gmail.com
EMAIL_HOST_PASSWORD=sua_senha_de_app
EMAIL_USE_TLS=True

# Configurações de Backup
BACKUP_ENABLED=True
BACKUP_SCHEDULE=0 2 * * *  # Todo dia às 2h da manhã

# Configurações de Integração
ESOCIAL_CERTIFICATE_PATH=/app/certificates/esocial.p12
ESOCIAL_CERTIFICATE_PASSWORD=senha_do_certificado
```

3. **Gere uma chave secreta:**
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### Instalação

1. **Construa e inicie os containers:**
```bash
docker-compose up -d --build
```

2. **Execute as migrações do banco:**
```bash
docker-compose exec web python manage.py migrate
```

3. **Crie um superusuário:**
```bash
docker-compose exec web python manage.py createsuperuser
```

4. **Colete arquivos estáticos:**
```bash
docker-compose exec web python manage.py collectstatic --noinput
```

5. **Configure dados iniciais:**
```bash
docker-compose exec web python manage.py setup_initial_data
```

### Verificação da Instalação

1. **Verifique se os containers estão rodando:**
```bash
docker-compose ps
```

2. **Acesse o sistema:**
- URL: http://localhost:8000
- Admin: http://localhost:8000/admin/

3. **Execute os testes:**
```bash
docker-compose exec web python manage.py test
```

## Instalação Manual

### Pré-requisitos

1. **Instalar Python 3.11+:**

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3.11-dev python3-pip
```

**Windows:**
- Baixe do site oficial python.org
- Certifique-se de marcar "Add to PATH"

**macOS:**
```bash
brew install python@3.11
```

2. **Instalar PostgreSQL:**

**Ubuntu/Debian:**
```bash
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

**Windows:**
- Baixe do site oficial postgresql.org

**macOS:**
```bash
brew install postgresql
brew services start postgresql
```

3. **Instalar Redis:**

**Ubuntu/Debian:**
```bash
sudo apt install redis-server
sudo systemctl start redis
sudo systemctl enable redis
```

**Windows:**
- Use WSL ou baixe versão para Windows

**macOS:**
```bash
brew install redis
brew services start redis
```

### Configuração do Banco de Dados

1. **Acesse o PostgreSQL:**
```bash
sudo -u postgres psql
```

2. **Crie o banco e usuário:**
```sql
CREATE DATABASE sistema_rh;
CREATE USER rh_user WITH PASSWORD 'senha_segura';
GRANT ALL PRIVILEGES ON DATABASE sistema_rh TO rh_user;
ALTER USER rh_user CREATEDB;
\q
```

### Instalação do Sistema

1. **Clone o repositório:**
```bash
git clone https://github.com/sua-empresa/sistema-rh.git
cd sistema-rh
```

2. **Crie ambiente virtual:**
```bash
python3.11 -m venv venv
source venv/bin/activate  # Linux/macOS
# ou
venv\Scripts\activate  # Windows
```

3. **Instale dependências:**
```bash
pip install -r requirements.txt
```

4. **Configure variáveis de ambiente:**
```bash
cp .env.example .env
# Edite o arquivo .env com suas configurações
```

5. **Execute migrações:**
```bash
python manage.py migrate
```

6. **Crie superusuário:**
```bash
python manage.py createsuperuser
```

7. **Colete arquivos estáticos:**
```bash
python manage.py collectstatic
```

8. **Configure dados iniciais:**
```bash
python manage.py setup_initial_data
```

### Executando o Sistema

**Desenvolvimento:**
```bash
python manage.py runserver 0.0.0.0:8000
```

**Produção com Gunicorn:**
```bash
gunicorn sistema_rh.wsgi:application --bind 0.0.0.0:8000 --workers 4
```

## Configuração de Produção

### Nginx como Proxy Reverso

1. **Instale o Nginx:**
```bash
sudo apt install nginx
```

2. **Configure o site:**
```bash
sudo nano /etc/nginx/sites-available/sistema-rh
```

```nginx
server {
    listen 80;
    server_name seu-dominio.com;
    
    # Redirecionar HTTP para HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name seu-dominio.com;
    
    # Certificados SSL
    ssl_certificate /path/to/certificate.crt;
    ssl_certificate_key /path/to/private.key;
    
    # Configurações SSL
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
    ssl_prefer_server_ciphers off;
    
    # Configurações de segurança
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload";
    
    # Arquivos estáticos
    location /static/ {
        alias /path/to/sistema-rh/static/;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
    
    location /media/ {
        alias /path/to/sistema-rh/media/;
        expires 1y;
        add_header Cache-Control "public";
    }
    
    # Proxy para aplicação
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # Configurações de upload
    client_max_body_size 100M;
}
```

3. **Ative o site:**
```bash
sudo ln -s /etc/nginx/sites-available/sistema-rh /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### SSL/TLS com Let's Encrypt

1. **Instale o Certbot:**
```bash
sudo apt install certbot python3-certbot-nginx
```

2. **Obtenha certificado:**
```bash
sudo certbot --nginx -d seu-dominio.com
```

3. **Configure renovação automática:**
```bash
sudo crontab -e
# Adicione a linha:
0 12 * * * /usr/bin/certbot renew --quiet
```

### Systemd Service

1. **Crie o arquivo de serviço:**
```bash
sudo nano /etc/systemd/system/sistema-rh.service
```

```ini
[Unit]
Description=Sistema RH Gunicorn daemon
Requires=sistema-rh.socket
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
RuntimeDirectory=gunicorn
WorkingDirectory=/path/to/sistema-rh
ExecStart=/path/to/sistema-rh/venv/bin/gunicorn \
          --access-logfile - \
          --workers 4 \
          --bind unix:/run/gunicorn/sistema-rh.sock \
          sistema_rh.wsgi:application
ExecReload=/bin/kill -s HUP $MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

2. **Crie o socket:**
```bash
sudo nano /etc/systemd/system/sistema-rh.socket
```

```ini
[Unit]
Description=Sistema RH gunicorn socket

[Socket]
ListenStream=/run/gunicorn/sistema-rh.sock
SocketUser=www-data

[Install]
WantedBy=sockets.target
```

3. **Ative o serviço:**
```bash
sudo systemctl daemon-reload
sudo systemctl start sistema-rh.socket
sudo systemctl enable sistema-rh.socket
```

## Configuração de Backup

### Backup Automático

1. **Crie script de backup:**
```bash
sudo nano /usr/local/bin/backup-sistema-rh.sh
```

```bash
#!/bin/bash

# Configurações
BACKUP_DIR="/backups/sistema-rh"
DB_NAME="sistema_rh"
DB_USER="rh_user"
DATE=$(date +%Y%m%d_%H%M%S)

# Criar diretório se não existir
mkdir -p $BACKUP_DIR

# Backup do banco de dados
pg_dump -U $DB_USER -h localhost $DB_NAME | gzip > $BACKUP_DIR/db_backup_$DATE.sql.gz

# Backup dos arquivos de mídia
tar -czf $BACKUP_DIR/media_backup_$DATE.tar.gz /path/to/sistema-rh/media/

# Backup das configurações
cp /path/to/sistema-rh/.env $BACKUP_DIR/env_backup_$DATE

# Remover backups antigos (manter últimos 30 dias)
find $BACKUP_DIR -name "*.gz" -mtime +30 -delete
find $BACKUP_DIR -name "*.tar.gz" -mtime +30 -delete
find $BACKUP_DIR -name "env_backup_*" -mtime +30 -delete

echo "Backup concluído: $DATE"
```

2. **Torne executável:**
```bash
sudo chmod +x /usr/local/bin/backup-sistema-rh.sh
```

3. **Configure cron:**
```bash
sudo crontab -e
# Adicione:
0 2 * * * /usr/local/bin/backup-sistema-rh.sh >> /var/log/backup-sistema-rh.log 2>&1
```

## Monitoramento

### Configuração do Prometheus

1. **Instale o Prometheus:**
```bash
# Baixe e instale conforme documentação oficial
wget https://github.com/prometheus/prometheus/releases/download/v2.40.0/prometheus-2.40.0.linux-amd64.tar.gz
```

2. **Configure coleta de métricas:**
```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'sistema-rh'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics/'
```

### Configuração do Grafana

1. **Instale o Grafana:**
```bash
sudo apt-get install -y software-properties-common
sudo add-apt-repository "deb https://packages.grafana.com/oss/deb stable main"
wget -q -O - https://packages.grafana.com/gpg.key | sudo apt-key add -
sudo apt-get update
sudo apt-get install grafana
```

2. **Configure dashboards:**
- Importe os dashboards da pasta `monitoring/grafana/`
- Configure alertas para métricas críticas

## Solução de Problemas

### Problemas Comuns

**Erro de conexão com banco:**
```bash
# Verifique se PostgreSQL está rodando
sudo systemctl status postgresql

# Teste conexão
psql -U rh_user -h localhost -d sistema_rh
```

**Erro de permissões:**
```bash
# Ajuste permissões dos arquivos
sudo chown -R www-data:www-data /path/to/sistema-rh/
sudo chmod -R 755 /path/to/sistema-rh/
```

**Erro de memória:**
```bash
# Verifique uso de memória
free -h
# Ajuste workers do Gunicorn se necessário
```

**Erro de SSL:**
```bash
# Verifique certificados
sudo certbot certificates
# Renove se necessário
sudo certbot renew
```

### Logs

**Localização dos logs:**
- Sistema: `/var/log/sistema-rh/`
- Nginx: `/var/log/nginx/`
- PostgreSQL: `/var/log/postgresql/`
- Systemd: `journalctl -u sistema-rh`

**Comandos úteis:**
```bash
# Logs em tempo real
tail -f /var/log/sistema-rh/sistema_rh.log

# Logs do Docker
docker-compose logs -f web

# Logs do systemd
journalctl -u sistema-rh -f
```

## Atualizações

### Processo de Atualização

1. **Backup completo:**
```bash
/usr/local/bin/backup-sistema-rh.sh
```

2. **Baixe nova versão:**
```bash
git pull origin main
# ou baixe novo ZIP
```

3. **Atualize dependências:**
```bash
pip install -r requirements.txt --upgrade
```

4. **Execute migrações:**
```bash
python manage.py migrate
```

5. **Colete arquivos estáticos:**
```bash
python manage.py collectstatic --noinput
```

6. **Reinicie serviços:**
```bash
sudo systemctl restart sistema-rh
sudo systemctl reload nginx
```

## Suporte

Para suporte na instalação:

- **📧 Email**: instalacao@sistema-rh.com
- **📞 Telefone**: (11) 1234-5678
- **💬 Chat**: Disponível no site
- **📚 Documentação**: https://docs.sistema-rh.com

**Horário de Atendimento**: Segunda a Sexta, 8h às 18h

---

*Guia atualizado em Janeiro 2025*