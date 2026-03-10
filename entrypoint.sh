#!/bin/bash
set -euo pipefail

echo "=== Iniciando ViewCongresso (container) ==="
echo "Diretorio: $(pwd)"
echo "Usuario: $(whoami)"
echo "Python: $(python --version 2>&1 || echo 'nao encontrado')"

if [[ ! -f "manage.py" ]]; then
    echo "ERRO: manage.py nao encontrado em $(pwd)"
    echo "Conteudo do diretorio:"
    ls -la
    exit 1
fi

# ----------------------------------------
# Aguardar PostgreSQL
# ----------------------------------------
if [[ "${WAIT_FOR_DB:-1}" == "1" ]]; then
    host="${POSTGRES_HOST:-db}"
    port="${POSTGRES_PORT:-5432}"
    timeout="${DB_WAIT_TIMEOUT:-90}"
    interval="${DB_WAIT_INTERVAL:-3}"

    echo "Aguardando PostgreSQL em ${host}:${port} (timeout=${timeout}s)..."

    end=$((SECONDS + timeout))
    while [[ $SECONDS -lt $end ]]; do
        if nc -z "$host" "$port" >/dev/null 2>&1; then
            echo "PostgreSQL disponivel!"
            break
        fi
        sleep "$interval"
    done

    if ! nc -z "$host" "$port" >/dev/null 2>&1; then
        echo "ERRO: Timeout - PostgreSQL nao disponivel apos ${timeout}s"
        exit 1
    fi
fi

# ----------------------------------------
# Aguardar Redis (se configurado)
# ----------------------------------------
if [[ "${WAIT_FOR_REDIS:-0}" == "1" ]]; then
    redis_host="${REDIS_HOST:-redis}"
    redis_port="${REDIS_PORT:-6379}"
    echo "Aguardando Redis em ${redis_host}:${redis_port}..."

    end=$((SECONDS + 30))
    while [[ $SECONDS -lt $end ]]; do
        if nc -z "$redis_host" "$redis_port" >/dev/null 2>&1; then
            echo "Redis disponivel!"
            break
        fi
        sleep 2
    done
fi

# ----------------------------------------
# Criar pasta de logs
# ----------------------------------------
mkdir -p logs

# ----------------------------------------
# Migracoes
# ----------------------------------------
if [[ "${RUN_MIGRATIONS:-1}" == "1" ]]; then
    echo "Aplicando migracoes..."
    python manage.py migrate --noinput ${EXTRA_MIGRATE_ARGS:-}
    echo "Migracoes aplicadas!"
fi

# ----------------------------------------
# Collectstatic
# ----------------------------------------
if [[ "${RUN_COLLECTSTATIC:-1}" == "1" ]]; then
    echo "Coletando estaticos..."
    python manage.py collectstatic ${COLLECTSTATIC_ARGS:---noinput} 2>/dev/null || echo "AVISO: collectstatic falhou (pode ser normal na primeira vez)"
    echo "Estaticos coletados!"
fi

# ----------------------------------------
# Django check (opcional)
# ----------------------------------------
if [[ "${RUN_HEALTH_CHECK:-0}" == "1" ]]; then
    echo "Rodando check --deploy..."
    python manage.py check --deploy || echo "AVISO: check --deploy retornou avisos"
fi

# ----------------------------------------
# Superuser (opcional)
# ----------------------------------------
if [[ "${CREATE_SUPERUSER:-0}" == "1" ]] && \
   [[ -n "${DJANGO_SUPERUSER_USERNAME:-}" ]] && \
   [[ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]]; then

    echo "Criando/atualizando superuser..."
    SUPERUSER_EMAIL="${DJANGO_SUPERUSER_EMAIL:-${DJANGO_SUPERUSER_USERNAME}@viewcongresso.com.br}"

    python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
username = '${DJANGO_SUPERUSER_USERNAME}'
email = '${SUPERUSER_EMAIL}'
password = '${DJANGO_SUPERUSER_PASSWORD}'
try:
    u = User.objects.get(username=username)
    u.set_password(password)
    u.is_staff = True
    u.is_superuser = True
    u.save()
    print(f'Superuser {username} atualizado')
except User.DoesNotExist:
    u = User.objects.create_superuser(username=username, email=email, password=password)
    print(f'Superuser {username} criado')
" || echo "AVISO: Falha ao criar superuser (pode ja existir)"
fi

# ----------------------------------------
# Iniciar Gunicorn
# ----------------------------------------
echo ""
echo "=== Iniciando Gunicorn ==="
echo "  Bind: ${GUNICORN_BIND:-0.0.0.0:8000}"
echo "  Workers: ${GUNICORN_WORKERS:-2}"
echo "  Threads: ${GUNICORN_THREADS:-2}"
echo ""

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
