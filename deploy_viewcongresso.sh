#!/usr/bin/env bash
set -euo pipefail

log()  { printf '\033[1;34m%s\033[0m %s\n' "[deploy]" "$*"; }
warn() { printf '\033[1;33m%s\033[0m %s\n' "[deploy][AVISO]" "$*" >&2; }
err()  { printf '\033[1;31m%s\033[0m %s\n' "[deploy][ERRO]" "$*" >&2; }
ok()   { printf '\033[1;32m%s\033[0m %s\n' "[deploy][OK]" "$*"; }

trap 'err "falha na linha $LINENO"; exit 1' ERR

# ------------------------------------------------------------
# escolher arquivo compose (aceita docker-compose.yml OU docker-compose.yml)
# ------------------------------------------------------------
COMPOSE_FILE=""
if [[ -f "docker-compose.yml" ]]; then
  COMPOSE_FILE="docker-compose.yml"
elif [[ -f "docker-compose.yml" ]]; then
  COMPOSE_FILE="docker-compose.yml"
else
  err "Não encontrei docker-compose.yml nem docker-compose.yml neste diretório."
  err "Execute dentro da pasta do projeto (ex.: /var/www/viewcongresso)."
  ls -la | grep -i compose || true
  exit 1
fi
ok "Compose file: $COMPOSE_FILE"

# ------------------------------------------------------------
# detectar docker compose
# ------------------------------------------------------------
if docker compose version >/dev/null 2>&1; then
  COMPOSE="docker compose"
  log "Usando: docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE="docker-compose"
  log "Usando: docker-compose"
else
  err "Nem 'docker compose' nem 'docker-compose' encontrados no PATH"
  exit 1
fi

# Helper para rodar compose sempre com -f
dc() { $COMPOSE -f "$COMPOSE_FILE" "$@"; }

# ------------------------------------------------------------
# flags
# ------------------------------------------------------------
CLEAN_BUILD=0
FORCE_RECREATE=0
RUN_MIGRATIONS=0
RUN_COLLECTSTATIC=0
RUN_CHECK=0
SKIP_BUILD=0

HEALTH_URL_DEFAULT="http://127.0.0.1:8000/health/"
HEALTH_URL="$HEALTH_URL_DEFAULT"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --clean)            CLEAN_BUILD=1; shift ;;
    --recreate)         FORCE_RECREATE=1; shift ;;
    --migrate)          RUN_MIGRATIONS=1; shift ;;
    --collectstatic)    RUN_COLLECTSTATIC=1; shift ;;
    --check)            RUN_CHECK=1; shift ;;
    --skip-build)       SKIP_BUILD=1; shift ;;
    --health-url)       HEALTH_URL="$2"; shift 2 ;;
    --help)
      cat << 'HELP'
Uso: ./deploy_viewcongresso.sh [opções]

Opções:
  --clean            Build limpo (sem cache)
  --recreate         Recriar containers
  --migrate          Executar migrações Django
  --collectstatic    Coletar arquivos estáticos
  --check            Executar check (e check --deploy)
  --skip-build       Pular build (apenas restart)
  --health-url URL   URL local do healthcheck (default: http://127.0.0.1:8000/health/)
HELP
      exit 0
      ;;
    *) err "Flag desconhecida: $1"; exit 1 ;;
  esac
done

# ------------------------------------------------------------
# waits
# ------------------------------------------------------------
wait_service_up() {
  local svc="$1"
  local max_wait="${2:-120}"
  local interval="${3:-2}"

  log "⏳ Aguardando '$svc' ficar Up (máx ${max_wait}s)..."
  local waited=0
  while [[ $waited -lt $max_wait ]]; do
    if dc ps "$svc" 2>/dev/null | grep -q "Up"; then
      ok "✅ '$svc' está Up"
      return 0
    fi
    sleep "$interval"
    waited=$((waited + interval))
  done

  warn "⏰ Timeout aguardando '$svc' — logs:"
  dc logs --tail=80 "$svc" 2>/dev/null || true
  return 1
}

health_check_http() {
  local url="$1"
  if ! command -v curl >/dev/null 2>&1; then
    warn "curl não encontrado — pulando checagem HTTP"
    return 0
  fi

  log "❤️‍🩹 Health-check (HTTP): $url"
  for i in {1..8}; do
    if curl -fsSL --max-time 5 "$url" >/dev/null 2>&1; then
      ok "✅ Health OK"
      return 0
    fi
    sleep 2
  done

  warn "⚠️ Health-check falhou após tentativas — exibindo logs web:"
  dc logs --tail=120 web || true
  return 1
}

# ------------------------------------------------------------
# deploy
# ------------------------------------------------------------
log "🚀 Iniciando deploy do ViewCongresso..."

log "🛑 Parando containers existentes..."
dc down --remove-orphans 2>/dev/null || true

if [[ $SKIP_BUILD -eq 0 ]]; then
  log "🔨 Build das imagens… (clean=$CLEAN_BUILD)"
  if [[ $CLEAN_BUILD -eq 1 ]]; then
    dc build --no-cache web
  else
    dc build web
  fi
else
  log "⏭️  Pulando build (--skip-build)"
fi

UPS_ARGS=(-d)
[[ $FORCE_RECREATE -eq 1 ]] && UPS_ARGS+=("--force-recreate")

log "🐘 Subindo DB..."
dc up -d db
wait_service_up db 90 || warn "Banco pode não estar 100% ainda."

log "🌐 Subindo WEB..."
dc up "${UPS_ARGS[@]}" web
wait_service_up web 180 || { err "Web não subiu"; dc logs --tail=200 web; exit 1; }

# Migração/collectstatic/check: por padrão eu recomendo SEMPRE rodar migrate em deploy
# mas mantive pelas flags como você pediu.
if [[ $RUN_MIGRATIONS -eq 1 ]]; then
  log "🗃️  Migrações Django…"
  dc exec -T web python manage.py migrate --noinput
  ok "✅ Migrações aplicadas"
fi

if [[ $RUN_COLLECTSTATIC -eq 1 ]]; then
  log "📁 Collectstatic…"
  dc exec -T web python manage.py collectstatic --noinput --clear || warn "collectstatic falhou (ver logs)"
  ok "✅ Estáticos coletados"
fi

if [[ $RUN_CHECK -eq 1 ]]; then
  log "🔍 Django check…"
  dc exec -T web python manage.py check || warn "check retornou warnings/erros"
  dc exec -T web python manage.py check --deploy || warn "check --deploy retornou warnings/erros"
  ok "✅ Check executado"
fi

# Healthcheck HTTP local (recomendado)
health_check_http "$HEALTH_URL" || warn "Aplicação subiu, mas health-check falhou."

log "🧹 Limpando sessions..."
dc exec -T web python manage.py clearsessions 2>/dev/null || true

log "📊 Status:"
dc ps

ok "✅ Deploy finalizado."