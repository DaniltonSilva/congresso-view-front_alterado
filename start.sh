#!/usr/bin/env bash
set -Eeuo pipefail

# ============================================
# 🚀 Start ViewCongresso (Docker Compose)
# ============================================

# --- Cores para output ---
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info() { echo -e "${BLUE}📘 ${NC}$*"; }
log_success() { echo -e "${GREEN}✅ ${NC}$*"; }
log_warning() { echo -e "${YELLOW}⚠️  ${NC}$*"; }
log_error() { echo -e "${RED}❌ ${NC}$*"; }
log_step() { echo -e "${BLUE}🚀 ${NC}$*"; }

# --- Configuráveis via env ---
PROJECT_ROOT="${PROJECT_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
WEB_SERVICE="${WEB_SERVICE:-web}"
DB_SERVICE="${DB_SERVICE:-db}"
COMPOSE_PROFILES="${COMPOSE_PROFILES:-prod}"
ENV_FILE="${ENV_FILE:-.env.prod}"
DATA_DIR="${DATA_DIR:-/var/lib/viewcongresso/postgres_data}"
POSTGRES_UID="${POSTGRES_UID:-999}"
POSTGRES_GID="${POSTGRES_GID:-999}"
MAX_WAIT_TIME="${MAX_WAIT_TIME:-180}"  # Tempo máximo de espera em segundos
WAIT_INTERVAL="${WAIT_INTERVAL:-5}"    # Intervalo entre verificações

# --- Descobrir binário do Compose ---
detect_compose() {
    if command -v docker &>/dev/null && docker compose version &>/dev/null 2>&1; then
        echo "docker compose"
    elif command -v docker-compose &>/dev/null; then
        echo "docker-compose"
    else
        log_error "Nem 'docker compose' nem 'docker-compose' encontrados."
        exit 1
    fi
}

COMPOSE=$(detect_compose)
log_info "Usando: $COMPOSE"

# --- Validar diretório do projeto ---
cd "$PROJECT_ROOT" || {
    log_error "Não foi possível acessar diretório: $PROJECT_ROOT"
    exit 1
}

# --- Encontrar arquivo docker-compose ---
find_compose_file() {
    local files=("docker-compose.yml" "docker-compose.yaml" "compose.yml" "compose.yaml")
    
    for file in "${files[@]}"; do
        if [[ -f "$file" ]]; then
            echo "$file"
            return 0
        fi
    done
    
    log_error "Arquivo docker-compose.yml não encontrado em: $PROJECT_ROOT"
    echo "   Arquivos disponíveis:"
    ls -la *.yml *.yaml 2>/dev/null || echo "   Nenhum arquivo YAML encontrado"
    exit 1
}

COMPOSE_FILE=$(find_compose_file)
log_info "Arquivo compose: $COMPOSE_FILE"

# --- Verificar arquivo .env ---
check_env_file() {
    if [[ ! -f "$ENV_FILE" ]] && [[ ! -f ".env" ]]; then
        log_warning "Arquivo $ENV_FILE ou .env não encontrado."
        
        # Verificar se há exemplo
        if [[ -f ".env.example" ]]; then
            log_warning "Copiando .env.example para .env..."
            cp .env.example .env
            log_warning "⚠️  Edite o arquivo .env com suas configurações!"
        elif [[ -f ".env.prod.example" ]]; then
            log_warning "Copiando .env.prod.example para .env.prod..."
            cp .env.prod.example .env.prod
            log_warning "⚠️  Edite o arquivo .env.prod com suas configurações!"
        else
            log_error "Nenhum arquivo .env encontrado e nenhum exemplo disponível."
            log_error "Crie um arquivo $ENV_FILE com as configurações necessárias."
            exit 1
        fi
    fi
    
    # Usar .env.prod se existir, senão .env
    if [[ -f "$ENV_FILE" ]]; then
        log_info "Usando arquivo de ambiente: $ENV_FILE"
    elif [[ -f ".env" ]]; then
        ENV_FILE=".env"
        log_info "Usando arquivo de ambiente: $ENV_FILE"
    fi
}

check_env_file

# --- Configurar diretório de dados do Postgres ---
setup_data_dir() {
    log_info "Configurando diretório de dados: $DATA_DIR"
    
    # Criar diretório se não existir
    if [[ ! -d "$DATA_DIR" ]]; then
        log_info "Criando diretório: $DATA_DIR"
        sudo mkdir -p "$DATA_DIR" 2>/dev/null || {
            mkdir -p "$DATA_DIR" || {
                log_error "Falha ao criar diretório: $DATA_DIR"
                exit 1
            }
        }
    fi
    
    # Aplicar permissões
    if sudo chown "${POSTGRES_UID}:${POSTGRES_GID}" "$DATA_DIR" 2>/dev/null; then
        log_success "Permissões aplicadas (${POSTGRES_UID}:${POSTGRES_GID})."
    elif chown "${POSTGRES_UID}:${POSTGRES_GID}" "$DATA_DIR" 2>/dev/null; then
        log_success "Permissões aplicadas (${POSTGRES_UID}:${POSTGRES_GID})."
    else
        log_warning "Não foi possível aplicar chown em $DATA_DIR (sem privilégios)."
        log_warning "Execute manualmente: sudo chown ${POSTGRES_UID}:${POSTGRES_GID} $DATA_DIR"
    fi
    
    sudo chmod 0750 "$DATA_DIR" 2>/dev/null || chmod 0750 "$DATA_DIR" 2>/dev/null || true
}

setup_data_dir

# --- Construir e iniciar serviços ---
start_services() {
    log_step "Iniciando serviços com $COMPOSE..."
    
    # Pull das imagens (opcional)
    if [[ "${SKIP_PULL:-0}" != "1" ]]; then
        log_info "Atualizando imagens..."
        $COMPOSE -f "$COMPOSE_FILE" pull --quiet 2>/dev/null || true
    fi
    
    # Build
    log_info "Construindo imagens..."
    $COMPOSE -f "$COMPOSE_FILE" build --progress plain
    
    # Subir serviços
    log_info "Iniciando containers..."
    $COMPOSE -f "$COMPOSE_FILE" up -d --remove-orphans
    
    log_success "Containers iniciados."
}

start_services

# --- Esperar serviços ficarem saudáveis ---
wait_for_services() {
    log_info "Aguardando serviços ficarem prontos (timeout: ${MAX_WAIT_TIME}s)..."
    
    local start_time=$(date +%s)
    local all_healthy=false
    
    while [[ $(($(date +%s) - start_time)) -lt $MAX_WAIT_TIME ]]; do
        local status=$($COMPOSE -f "$COMPOSE_FILE" ps --format json 2>/dev/null | grep -c '"State":"running"')
        local total=$($COMPOSE -f "$COMPOSE_FILE" ps --format json 2>/dev/null | grep -c '"Name"')
        
        if [[ $status -eq $total ]]; then
            # Verificar health se disponível
            if $COMPOSE -f "$COMPOSE_FILE" ps --format json 2>/dev/null | grep -q '"Health":'; then
                local healthy=$($COMPOSE -f "$COMPOSE_FILE" ps --format json 2>/dev/null | grep -c '"Health":"healthy"')
                local total_health=$($COMPOSE -f "$COMPOSE_FILE" ps --format json 2>/dev/null | grep -c '"Health":')
                
                if [[ $healthy -eq $total_health ]]; then
                    all_healthy=true
                    break
                fi
                log_info "Serviços saudáveis: $healthy/$total_health"
            else
                all_healthy=true
                break
            fi
        fi
        
        log_info "Serviços rodando: $status/$total"
        sleep $WAIT_INTERVAL
    done
    
    if $all_healthy; then
        log_success "Todos os serviços estão prontos!"
    else
        log_warning "Timeout aguardando serviços. Verificando status..."
        $COMPOSE -f "$COMPOSE_FILE" ps
    fi
}

wait_for_services

# --- Executar migrações ---
run_migrations() {
    log_step "Executando migrações do Django..."
    
    local max_retries=3
    local retry_count=0
    
    while [[ $retry_count -lt $max_retries ]]; do
        if $COMPOSE -f "$COMPOSE_FILE" exec -T "$WEB_SERVICE" \
            python manage.py migrate --noinput 2>&1; then
            log_success "Migrações aplicadas com sucesso."
            return 0
        fi
        
        retry_count=$((retry_count + 1))
        log_warning "Falha na migração (tentativa $retry_count/$max_retries). Aguardando..."
        sleep 10
    done
    
    log_error "Falha ao executar migrações após $max_retries tentativas."
    return 1
}

run_migrations || true  # Continua mesmo se migrações falharem

# --- Coletar arquivos estáticos ---
collect_static() {
    log_step "Coletando arquivos estáticos..."
    
    if $COMPOSE -f "$COMPOSE_FILE" exec -T "$WEB_SERVICE" \
        python manage.py collectstatic --noinput --clear 2>&1; then
        log_success "Arquivos estáticos coletados."
    else
        log_warning "Falha ao coletar arquivos estáticos."
    fi
}

collect_static

# --- Criar superusuário (opcional) ---
create_superuser() {
    if [[ -n "${DJANGO_SUPERUSER_USERNAME:-}" ]] && \
       [[ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]] && \
       [[ -n "${DJANGO_SUPERUSER_EMAIL:-}" ]]; then
        
        log_step "Criando/verificando superusuário: $DJANGO_SUPERUSER_USERNAME"
        
        $COMPOSE -f "$COMPOSE_FILE" exec -T "$WEB_SERVICE" \
            python -c "
import os, sys, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'viewcongresso.settings')
sys.path.insert(0, '/app')
django.setup()

from django.contrib.auth import get_user_model
User = get_user_model()

username = os.environ['DJANGO_SUPERUSER_USERNAME']
email = os.environ['DJANGO_SUPERUSER_EMAIL']
password = os.environ['DJANGO_SUPERUSER_PASSWORD']

try:
    user = User.objects.get(username=username)
    print(f'✅ Superusuário {username} já existe.')
except User.DoesNotExist:
    user = User.objects.create_superuser(username, email, password)
    print(f'✅ Superusuário {username} criado com sucesso.')
except Exception as e:
    print(f'❌ Erro ao criar superusuário: {e}')
    sys.exit(1)
" 2>&1 || log_warning "Não foi possível criar/verificar superusuário."
    else
        log_info "Variáveis de superusuário não definidas. Pulando criação."
    fi
}

create_superuser

# --- Health check final ---
final_health_check() {
    local app_url="${APP_URL:-http://localhost}"
    local health_endpoint="${HEALTH_ENDPOINT:-/health/}"
    
    log_step "Verificando saúde da aplicação..."
    
    # Tenta várias URLs possíveis
    local urls=(
        "http://localhost:8000$health_endpoint"
        "$app_url$health_endpoint"
    )
    
    for url in "${urls[@]}"; do
        log_info "Testando: $url"
        if command -v curl &>/dev/null; then
            if curl -fsSL --max-time 10 "$url" &>/dev/null; then
                log_success "✅ Aplicação respondendo em: $url"
                return 0
            fi
        elif command -v wget &>/dev/null; then
            if wget -q --timeout=10 --tries=1 -O /dev/null "$url" &>/dev/null; then
                log_success "✅ Aplicação respondendo em: $url"
                return 0
            fi
        fi
    done
    
    log_warning "⚠️  Não foi possível verificar saúde via HTTP. Verifique manualmente."
    return 1
}

final_health_check || true

# --- Status final ---
show_final_status() {
    log_success "========================================="
    log_success "🚀 ViewCongresso iniciado com sucesso!"
    log_success "========================================="
    
    echo ""
    log_info "📊 Status dos serviços:"
    $COMPOSE -f "$COMPOSE_FILE" ps
    
    echo ""
    log_info "🌐 URLs da aplicação:"
    echo "   Frontend:      ${APP_URL:-http://localhost}"
    echo "   Admin Django:  ${APP_URL:-http://localhost}/admin/"
    echo "   API Health:    ${APP_URL:-http://localhost}/health/"
    echo "   Estáticos:     ${APP_URL:-http://localhost}/static/"
    echo "   Mídia:         ${APP_URL:-http://localhost}/media/"
    
    echo ""
    log_info "🔧 Comandos úteis:"
    echo "   Ver logs:      $COMPOSE -f $COMPOSE_FILE logs -f"
    echo "   Reiniciar:     $COMPOSE -f $COMPOSE_FILE restart web"
    echo "   Shell:         $COMPOSE -f $COMPOSE_FILE exec web bash"
    echo "   Django shell:  $COMPOSE -f $COMPOSE_FILE exec web python manage.py shell"
    
    echo ""
    log_info "📈 Monitoramento:"
    echo "   Docker stats:  docker stats"
    echo "   Logs do app:   docker logs viewcongresso_web --tail 50"
    
    echo ""
    log_success "✅ Implantação concluída!"
}

show_final_status

exit 0