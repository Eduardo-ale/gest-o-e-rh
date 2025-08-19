#!/bin/bash
# Script para configurar SSL/TLS no Sistema RH

set -e

DOMAIN=${1:-sistema-rh.local}
SSL_DIR="nginx/ssl"
EMAIL=${2:-admin@sistema-rh.local}

echo "Configurando SSL para domínio: $DOMAIN"

# Criar diretório SSL se não existir
mkdir -p $SSL_DIR

# Função para gerar certificado auto-assinado (desenvolvimento)
generate_self_signed() {
    echo "Gerando certificado auto-assinado para desenvolvimento..."
    
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout $SSL_DIR/sistema-rh.key \
        -out $SSL_DIR/sistema-rh.crt \
        -subj "/C=BR/ST=SP/L=SaoPaulo/O=SistemaRH/CN=$DOMAIN"
    
    echo "Certificado auto-assinado criado em $SSL_DIR/"
}

# Função para obter certificado Let's Encrypt (produção)
generate_letsencrypt() {
    echo "Obtendo certificado Let's Encrypt para produção..."
    
    # Verificar se certbot está instalado
    if ! command -v certbot &> /dev/null; then
        echo "Instalando certbot..."
        apt-get update
        apt-get install -y certbot python3-certbot-nginx
    fi
    
    # Obter certificado
    certbot --nginx -d $DOMAIN --email $EMAIL --agree-tos --non-interactive
    
    # Configurar renovação automática
    echo "0 12 * * * /usr/bin/certbot renew --quiet" | crontab -
    
    echo "Certificado Let's Encrypt configurado para $DOMAIN"
}

# Verificar se é ambiente de produção
if [[ "$ENVIRONMENT" == "production" ]]; then
    generate_letsencrypt
else
    generate_self_signed
fi

# Configurar permissões
chmod 600 $SSL_DIR/sistema-rh.key
chmod 644 $SSL_DIR/sistema-rh.crt

echo "SSL configurado com sucesso!"