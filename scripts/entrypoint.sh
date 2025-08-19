#!/bin/bash
set -e

echo "Iniciando Sistema RH..."

# Aguardar banco de dados
echo "Aguardando banco de dados..."
while ! nc -z db 5432; do
  sleep 0.1
done
echo "Banco de dados disponível!"

# Executar migrações
echo "Executando migrações..."
python manage.py migrate --noinput

# Coletar arquivos estáticos
echo "Coletando arquivos estáticos..."
python manage.py collectstatic --noinput

# Criar superusuário se não existir
echo "Verificando superusuário..."
python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(is_superuser=True).exists():
    User.objects.create_superuser('admin', 'admin@sistema-rh.local', 'admin123')
    print('Superusuário criado: admin/admin123')
else:
    print('Superusuário já existe')
"

# Configurar dados iniciais
echo "Configurando dados iniciais..."
python manage.py setup_initial_data

# Verificar saúde do sistema
echo "Verificando saúde do sistema..."
python manage.py check --deploy

# Iniciar Gunicorn
echo "Iniciando Gunicorn..."
exec gunicorn sistema_rh.wsgi:application -c gunicorn.conf.py