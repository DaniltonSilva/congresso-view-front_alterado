#!/bin/bash
set -euo pipefail

echo "=== Iniciando ViewCongresso (container) ==="
echo "Diretório: $(pwd)"
echo "Usuário: $(whoami)"
echo "Python: $(python --version || true)"

# sanity checks
if [[ ! -f "manage.py" ]]; then
  echo "❌ manage.py não encontrado em $(pwd). Verifique WORKDIR / cópia do projeto no Dockerfile."
  ls -la
  exit 1
fi

# Aguarda DB
if [[ "${WAIT_FOR_DB:-1}" == "1" ]]; then
  host="${POSTGRES_HOST:-db}"
  port="${POSTGRES_PORT:-5432}"
  timeout="${DB_WAIT_TIMEOUT:-90}"
  interval="${DB_WAIT_INTERVAL:-3}"

  echo "Aguardando PostgreSQL em ${host}:${port} (timeout=${timeout}s)..."

  end=$((SECONDS + timeout))
  while [[ $SECONDS -lt $end ]]; do
    if nc -z "$host" "$port" >/dev/null 2>&1; then
      echo "✅ PostgreSQL disponível"
      break
    fi
    sleep "$interval"
  done

  if ! nc -z "$host" "$port" >/dev/null 2>&1; then
    echo "❌ Timeout: PostgreSQL não disponível após ${timeout}s"
    exit 1
  fi
fi

# Migrações
if [[ "${RUN_MIGRATIONS:-1}" == "1" ]]; then
  echo "Aplicando migrações..."
  python manage.py migrate ${EXTRA_MIGRATE_ARGS:-}
fi

# Collectstatic
if [[ "${RUN_COLLECTSTATIC:-1}" == "1" ]]; then
  echo "Coletando estáticos..."
  python manage.py collectstatic ${COLLECTSTATIC_ARGS:---noinput}
fi

# Check deploy (opcional)
if [[ "${RUN_HEALTH_CHECK:-0}" == "1" ]]; then
  echo "Rodando check --deploy..."
  python manage.py check --deploy
fi

# Superuser (opcional)
if [[ "${CREATE_SUPERUSER:-0}" == "1" ]] && \
   [[ -n "${DJANGO_SUPERUSER_USERNAME:-}" ]] && \
   [[ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]]; then

  echo "Criando/ajustando superuser..."
  python manage.py createsuperuser --noinput \
    --username "${DJANGO_SUPERUSER_USERNAME}" \
    --email "${DJANGO_SUPERUSER_EMAIL:-${DJANGO_SUPERUSER_USERNAME}@viewcongresso.com.br}" || true

  python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
u, _ = User.objects.get_or_create(username='${DJANGO_SUPERUSER_USERNAME}', defaults={'email':'${DJANGO_SUPERUSER_EMAIL:-${DJANGO_SUPERUSER_USERNAME}@viewcongresso.com.br}'})
u.set_password('${DJANGO_SUPERUSER_PASSWORD}')
u.is_staff=True
u.is_superuser=True
u.save()
print('OK superuser')
"
fi

echo "=== Iniciando Gunicorn ==="
exec gunicorn viewcongresso.wsgi:application \
  --bind "${GUNICORN_BIND:-0.0.0.0:8000}" \
  --workers "${GUNICORN_WORKERS:-2}" \
  --threads "${GUNICORN_THREADS:-2}" \
  --timeout "${GUNICORN_TIMEOUT:-180}" \
  --keep-alive "${GUNICORN_KEEPALIVE:-5}" \
  --graceful-timeout "${GUNICORN_GRACEFUL_TIMEOUT:-30}" \
  --max-requests "${GUNICORN_MAX_REQUESTS:-1000}" \
  --max-requests-jitter "${GUNICORN_MAX_REQUESTS_JITTER:-100}" \
  --access-logfile "${ACCESS_LOG:--}" \
  --error-logfile "${ERROR_LOG:--}" \
  --log-level "${LOG_LEVEL:-info}"
