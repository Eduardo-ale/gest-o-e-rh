#!/bin/bash
# Script de deploy automatizado para Sistema RH

set -e

# Configurações
ENVIRONMENT=${1:-production}
BACKUP_BEFORE_DEPLOY=${2:-true}
DOMAIN=${3:-sistema-rh.local}

echo "=== Deploy do Sistema RH - Ambiente: $ENVIRONMENT ==="

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Verificar se Docker está rodando
if ! docker info > /dev/null 2>&1; then
    log_error "Docker não está rodando!"
    exit 1
fi

# Verificar se arquivo .env existe
if [[ ! -f .env ]]; then
    log_error "Arquivo .env não encontrado!"
    log_info "Criando arquivo .env de exemplo..."
    cp .env.example .env
    log_warn "Configure o arquivo .env antes de continuar!"
    exit 1
fi

# Carregar variáveis de ambiente
source .env

# Backup antes do deploy
if [[ "$BACKUP_BEFORE_DEPLOY" == "true" ]]; then
    log_info "Criando backup antes do deploy..."
    ./scripts/backup.sh
fi

# Parar serviços existentes
log_info "Parando serviços existentes..."
docker-compose down --remove-orphans

# Limpar imagens antigas
log_info "Limpando imagens antigas..."
docker system prune -f

# Construir novas imagens
log_info "Construindo novas imagens..."
docker-compose build --no-cache

# Configurar SSL
log_info "Configurando SSL..."
chmod +x scripts/setup-ssl.sh
ENVIRONMENT=$ENVIRONMENT ./scripts/setup-ssl.sh $DOMAIN

# Iniciar serviços
log_info "Iniciando serviços..."
docker-compose up -d

# Aguardar serviços ficarem prontos
log_info "Aguardando serviços ficarem prontos..."
sleep 30

# Verificar saúde dos serviços
log_info "Verificando saúde dos serviços..."
for service in web db redis nginx; do
    if docker-compose ps $service | grep -q "Up"; then
        log_info "✓ $service está rodando"
    else
        log_error "✗ $service não está rodando"
        docker-compose logs $service
        exit 1
    fi
done

# Executar testes de fumaça
log_info "Executando testes de fumaça..."
./scripts/smoke-tests.sh

# Verificar métricas
log_info "Verificando métricas..."
if curl -f http://localhost:8000/metrics > /dev/null 2>&1; then
    log_info "✓ Métricas disponíveis"
else
    log_warn "✗ Métricas não disponíveis"
fi

# Mostrar status final
log_info "=== Status dos Serviços ==="
docker-compose ps

log_info "=== URLs de Acesso ==="
log_info "Sistema RH: https://$DOMAIN"
log_info "Grafana: http://localhost:3000"
log_info "Prometheus: http://localhost:9090"

log_info "Deploy concluído com sucesso!"