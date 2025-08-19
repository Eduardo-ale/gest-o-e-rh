# Dockerfile para Sistema RH
FROM python:3.11-slim

# Definir variáveis de ambiente
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DJANGO_SETTINGS_MODULE=sistema_rh.settings

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \
    postgresql-client \
    nginx \
    supervisor \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Criar usuário não-root
RUN useradd --create-home --shell /bin/bash app

# Definir diretório de trabalho
WORKDIR /app

# Copiar requirements e instalar dependências Python
COPY requirements.txt requirements-prod.txt ./
RUN pip install --no-cache-dir -r requirements-prod.txt

# Copiar código da aplicação
COPY . .

# Criar diretórios necessários
RUN mkdir -p /app/static /app/media /app/logs /var/log/gunicorn

# Definir permissões
RUN chown -R app:app /app /var/log/gunicorn
RUN chmod +x /app/scripts/entrypoint.sh

# Coletar arquivos estáticos
RUN python manage.py collectstatic --noinput

# Expor porta
EXPOSE 8000

# Definir usuário
USER app

# Comando de entrada
CMD ["/app/scripts/entrypoint.sh"]