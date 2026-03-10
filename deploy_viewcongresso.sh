#!/usr/bin/env bash
set -euo pipefail

log()  { printf '\033[1;34m%s\033[0m %s\n' "[deploy]" "$*"; }
warn() { printf '\033[1;33m%s\033[0m %s\n' "[deploy][AVISO]" "$*" >&2; }
err()  { printf '\033[1;31m%s\033[0m %s\n' "[deploy][ERRO]" "$*" >&2; }
ok()   { printf '\033[1;32m%s\033[0m %s\n' "[deploy][OK]" "$*"; }

trap 'err "falha na linha $LINENO"; exit 1' ERR

# ------------------------------------------------------------
# Detectar diretorio do projeto
# ------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# ------------------------------------------------------------
# Escolher arquivo compose
# ------------------------------------------------------------
COMPOSE_FILE=""
if [[ -f "docker-compose.yml" ]]; then
    COMPOSE_FILE="docker-compose.yml"
elif [[ -f "docker-compose.yaml" ]]; then
    COMPOSE_FILE="docker-compose.yaml"
else
    err "Nao encontrei docker-compose.yml neste diretorio: $(pwd)"
    ls -la | grep -i compose || true
    exit 1
fi
ok "Compose file: $COMPOSE_FILE"

# ------------------------------------------------------------
# Detectar docker compose
# ------------------------------------------------------------
if docker compose version >/dev/null 2>&1; then
    COMPOSE="docker compose"
    log "Usando: docker compose (plugin)"
elif command -v docker-compose >/dev/null 2>&1; then
    COMPOSE="docker-compose"
    log "Usando: docker-compose (standalone)"
else
    err "Nem 'docker compose' nem 'docker-compose' encontrados no PATH"
    err "Instale com: apt install docker-compose-plugin"
    exit 1
fi

dc() { $COMPOSE -f "$COMPOSE_FILE" "$@"; }

# ------------------------------------------------------------
# Flags
# ------------------------------------------------------------
CLEAN_BUILD=0
FORCE_RECREATE=0
RUN_MIGRATIONS=1
RUN_COLLECTSTATIC=1
RUN_CHECK=0
SKIP_BUILD=0
PULL_GIT=0

HEALTH_URL="http://127.0.0.1:8000/healthz/"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --clean)            CLEAN_BUILD=1; shift ;;
        --recreate)         FORCE_RECREATE=1; shift ;;
        --migrate)          RUN_MIGRATIONS=1; shift ;;
        --no-migrate)       RUN_MIGRATIONS=0; shift ;;
        --collectstatic)    RUN_COLLECTSTATIC=1; shift ;;
        --no-collectstatic) RUN_COLLECTSTATIC=0; shift ;;
        --check)            RUN_CHECK=1; shift ;;
        --skip-build)       SKIP_BUILD=1; shift ;;
        --pull)             PULL_GIT=1; shift ;;
        --health-url)       HEALTH_URL="$2"; shift 2 ;;
        --help|-h)
            cat << 'HELP'
Uso: ./deploy_viewcongresso.sh [opcoes]

Opcoes:
  --clean              Build limpo (sem cache Docker)
  --recreate           Recriar containers (force-recreate)
  --migrate            Executar migracoes Django (padrao: SIM)
  --no-migrate         Pular migracoes
  --collectstatic      Coletar arquivos estaticos (padrao: SIM)
  --no-collectstatic   Pular collectstatic
  --check              Executar django check e check --deploy
  --skip-build         Pular build (apenas restart containers)
  --pull               Fazer git pull antes do deploy
  --health-url URL     URL do healthcheck (default: http://127.0.0.1:8000/healthz/)
  --help, -h           Mostrar esta ajuda

Exemplos:
  ./deploy_viewcongresso.sh                    # Deploy padrao (build + migrate + static)
  ./deploy_viewcongresso.sh --pull             # Git pull + deploy completo
  ./deploy_viewcongresso.sh --clean --check    # Build limpo com verificacao
  ./deploy_viewcongresso.sh --skip-build       # Apenas reiniciar containers
HELP
            exit 0
            ;;
        *) err "Flag desconhecida: $1 (use --help)"; exit 1 ;;
    esac
done

# ------------------------------------------------------------
# Git pull (opcional)
# ------------------------------------------------------------
if [[ $PULL_GIT -eq 1 ]]; then
    log "Fazendo git pull..."
    git pull || warn "git pull falhou - continuando com codigo local"
fi

# ------------------------------------------------------------
# Funcoes auxiliares
# ------------------------------------------------------------
wait_service_up() {
    local svc="$1"
    local max_wait="${2:-120}"
    local interval="${3:-3}"

    log "Aguardando '$svc' ficar Up (max ${max_wait}s)..."
    local waited=0
    while [[ $waited -lt $max_wait ]]; do
        if dc ps "$svc" 2>/dev/null | grep -qE "(Up|running|healthy)"; then
            ok "'$svc' esta Up"
            return 0
        fi
        sleep "$interval"
        waited=$((waited + interval))
    done

    warn "Timeout aguardando '$svc' - ultimas linhas do log:"
    dc logs --tail=40 "$svc" 2>/dev/null || true
    return 1
}

health_check_http() {
    local url="$1"
    if ! command -v curl >/dev/null 2>&1; then
        warn "curl nao encontrado - pulando health check HTTP"
        return 0
    fi

    log "Health-check: $url"
    for i in {1..10}; do
        if curl -fsSL --max-time 5 "$url" >/dev/null 2>&1; then
            ok "Health OK"
            return 0
        fi
        sleep 3
    done

    warn "Health-check falhou apos 10 tentativas - logs web:"
    dc logs --tail=60 web || true
    return 1
}

# ------------------------------------------------------------
# Deploy
# ------------------------------------------------------------
log "Iniciando deploy do ViewCongresso..."
echo ""

log "Parando containers existentes..."
dc down --remove-orphans 2>/dev/null || true

if [[ $SKIP_BUILD -eq 0 ]]; then
    log "Build das imagens (clean=$CLEAN_BUILD)..."
    if [[ $CLEAN_BUILD -eq 1 ]]; then
        dc build --no-cache web
    else
        dc build web
    fi
    ok "Build concluido"
else
    log "Pulando build (--skip-build)"
fi

UPS_ARGS=(-d)
[[ $FORCE_RECREATE -eq 1 ]] && UPS_ARGS+=("--force-recreate")

log "Subindo DB + Redis..."
dc up -d db redis
wait_service_up db 90 || warn "DB pode nao estar 100% ainda"
wait_service_up redis 30 || warn "Redis pode nao estar 100% ainda"

log "Subindo WEB..."
dc up "${UPS_ARGS[@]}" web
wait_service_up web 180 || { err "Web nao subiu!"; dc logs --tail=100 web; exit 1; }

if [[ $RUN_MIGRATIONS -eq 1 ]]; then
    log "Executando migracoes Django..."
    dc exec -T web python manage.py migrate --noinput
    ok "Migracoes aplicadas"
fi

if [[ $RUN_COLLECTSTATIC -eq 1 ]]; then
    log "Coletando arquivos estaticos..."
    dc exec -T web python manage.py collectstatic --noinput || warn "collectstatic falhou"
    ok "Estaticos coletados"
fi

if [[ $RUN_CHECK -eq 1 ]]; then
    log "Django check..."
    dc exec -T web python manage.py check || warn "check retornou warnings"
    dc exec -T web python manage.py check --deploy || warn "check --deploy retornou warnings"
    ok "Check executado"
fi

log "Subindo Nginx..."
dc up -d nginx
wait_service_up nginx 60 || warn "Nginx pode nao estar 100%"
# Copiar staticfiles do container para o host (para o Nginx do host servir)
log "Copiando staticfiles para o host..."
docker cp viewcongresso_web:/app/staticfiles /var/www/viewcongresso/staticfiles 2>/dev/null || warn "Nao foi possivel copiar staticfiles"
docker cp viewcongresso_web:/app/media /var/www/viewcongresso/media 2>/dev/null || true
ok "Staticfiles copiados"
# Recarregar Nginx do HOST (nao o do Docker)
log "Recarregando Nginx do host..."
if command -v nginx >/dev/null 2>&1; then
    # Instalar config se nao existir
    if [[ ! -f "/etc/nginx/sites-available/viewcongresso" ]]; then
        if [[ -f "viewcongresso_nginx.conf" ]]; then
            cp viewcongresso_nginx.conf /etc/nginx/sites-available/viewcongresso
            ln -sf /etc/nginx/sites-available/viewcongresso /etc/nginx/sites-enabled/
            ok "Config Nginx instalada"
        else
            warn "Arquivo viewcongresso_nginx.conf nao encontrado na raiz do projeto"
        fi
    fi
    nginx -t 2>/dev/null && systemctl reload nginx && ok "Nginx recarregado" || warn "Nginx reload falhou"
else
    warn "Nginx nao encontrado no host"
fi

# Copiar staticfiles do container para o host (para o Nginx do host servir)
log "Copiando staticfiles para o host..."
docker cp viewcongresso_web:/app/staticfiles /var/www/viewcongresso/staticfiles 2>/dev/null || warn "Nao foi possivel copiar staticfiles"
docker cp viewcongresso_web:/app/media /var/www/viewcongresso/media 2>/dev/null || true
ok "Staticfiles copiados"

# Recarregar Nginx do HOST (nao o do Docker)
log "Recarregando Nginx do host..."
if command -v nginx >/dev/null 2>&1; then
    # Instalar config se nao existir
    if [[ ! -f "/etc/nginx/sites-available/viewcongresso" ]]; then
        if [[ -f "viewcongresso_nginx.conf" ]]; then
            cp viewcongresso_nginx.conf /etc/nginx/sites-available/viewcongresso
            ln -sf /etc/nginx/sites-available/viewcongresso /etc/nginx/sites-enabled/
            ok "Config Nginx instalada"
        else
            warn "Arquivo viewcongresso_nginx.conf nao encontrado na raiz do projeto"
        fi
    fi
    nginx -t 2>/dev/null && systemctl reload nginx && ok "Nginx recarregado" || warn "Nginx reload falhou"
else
    warn "Nginx nao encontrado no host"
fi

health_check_http "$HEALTH_URL" || warn "Aplicacao subiu, mas health-check HTTP falhou"

log "Limpando sessoes expiradas..."
dc exec -T web python manage.py clearsessions 2>/dev/null || true

echo ""
log "Status dos containers:"
dc ps
echo ""

ok "Deploy finalizado!"
echo ""
echo "  Acesse: http://viewcongresso.com.br"
echo "  Admin:  http://viewcongresso.com.br/admin/"
echo ""
echo "  Comandos uteis:"
echo "    Logs web:     $COMPOSE -f $COMPOSE_FILE logs -f web"
echo "    Shell Django: $COMPOSE -f $COMPOSE_FILE exec web python manage.py shell"
echo "    Restart:      $COMPOSE -f $COMPOSE_FILE restart web"
echo ""
