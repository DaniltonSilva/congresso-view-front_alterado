#!/bin/bash
set -e

echo "🔐 Iniciando script de entrada de produção (entrypoint.prod.sh)..."

# Criar diretórios necessários para arquivos estáticos e de mídia (caso não existam)
echo "📁 Verificando diretórios estáticos e de mídia..."
mkdir -p /app/static /app/media

# Aplicar migrações
echo "📂 Aplicando migrações do banco de dados..."
python manage.py migrate --noinput

# Coletar arquivos estáticos
echo "🎯 Coletando arquivos estáticos..."
python manage.py collectstatic --noinput

# Criar superusuário automático (opcional)
# echo "👤 Criando superusuário..."
# python manage.py createsuperuser --noinput || true

# Iniciar servidor Gunicorn
echo "🚀 Iniciando o servidor Gunicorn..."
exec gunicorn viewcongresso.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 3 \
    --timeout 120 \
    --log-level=info \
    --access-logfile=- \
    --error-logfile=-