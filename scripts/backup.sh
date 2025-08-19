#!/bin/bash
# Script de backup para Sistema RH

set -e

BACKUP_DIR="backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_NAME="backup_completo_$TIMESTAMP"

echo "=== Backup do Sistema RH ==="

# Criar diretório de backup
mkdir -p $BACKUP_DIR

# Backup do banco de dados
echo "Fazendo backup do banco de dados..."
docker-compose exec -T db pg_dump -U sistema_rh_user sistema_rh > $BACKUP_DIR/database_$TIMESTAMP.sql

# Backup dos arquivos de mídia
echo "Fazendo backup dos arquivos de mídia..."
tar -czf $BACKUP_DIR/media_$TIMESTAMP.tar.gz media/

# Backup dos logs
echo "Fazendo backup dos logs..."
tar -czf $BACKUP_DIR/logs_$TIMESTAMP.tar.gz logs/

# Backup das configurações
echo "Fazendo backup das configurações..."
tar -czf $BACKUP_DIR/config_$TIMESTAMP.tar.gz \
    .env \
    nginx/ \
    monitoring/ \
    scripts/

# Criar arquivo completo
echo "Criando backup completo..."
cd $BACKUP_DIR
zip -r $BACKUP_NAME.zip \
    database_$TIMESTAMP.sql \
    media_$TIMESTAMP.tar.gz \
    logs_$TIMESTAMP.tar.gz \
    config_$TIMESTAMP.tar.gz

# Limpar arquivos temporários
rm database_$TIMESTAMP.sql \
   media_$TIMESTAMP.tar.gz \
   logs_$TIMESTAMP.tar.gz \
   config_$TIMESTAMP.tar.gz

cd ..

echo "Backup criado: $BACKUP_DIR/$BACKUP_NAME.zip"

# Manter apenas os 10 backups mais recentes
echo "Limpando backups antigos..."
cd $BACKUP_DIR
ls -t backup_completo_*.zip | tail -n +11 | xargs -r rm
cd ..

echo "Backup concluído!"