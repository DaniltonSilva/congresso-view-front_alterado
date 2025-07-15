#!/bin/bash
set -e

echo "📂 Aplicando migrações Django..."
python manage.py migrate --noinput

echo "🎯 Coletando arquivos estáticos Django..."
python manage.py collectstatic --noinput

echo "🚀 Iniciando o servidor Gunicorn..."
exec gunicorn viewcongresso.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 3 \
    --timeout 120 \
    --log-level=info \
    --access-logfile=- \
    --error-logfile=-