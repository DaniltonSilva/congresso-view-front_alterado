@echo off
setlocal ENABLEDELAYEDEXPANSION

REM ==========================================
REM Deploy ViewCongresso - Windows
REM ==========================================
echo.
echo ==========================================
echo 🌐 DEPLOY VIEWCONGRESSO (Windows)
echo ==========================================
echo.

REM ---------- Cores (se suportado) ----------
if not exist "%TEMP%\colors.bat" (
    echo @echo off > "%TEMP%\colors.bat"
    echo if /I "%~1"=="RED" echo [91m%~2[0m >> "%TEMP%\colors.bat"
    echo if /I "%~1"=="GREEN" echo [92m%~2[0m >> "%TEMP%\colors.bat"
    echo if /I "%~1"=="YELLOW" echo [93m%~2[0m >> "%TEMP%\colors.bat"
    echo if /I "%~1"=="BLUE" echo [94m%~2[0m >> "%TEMP%\colors.bat"
    echo if /I "%~1"=="MAGENTA" echo [95m%~2[0m >> "%TEMP%\colors.bat"
    echo if /I "%~1"=="CYAN" echo [96m%~2[0m >> "%TEMP%\colors.bat"
)

REM ---------- Funções de log ----------
:log
    echo [%time:~0,8%] %~1
    goto :eof

:success
    echo [%time:~0,8%] ✅ %~1
    goto :eof

:warn
    echo [%time:~0,8%] ⚠️  %~1
    goto :eof

:error
    echo [%time:~0,8%] ❌ %~1
    goto :eof

REM ---------- Parse de argumentos ----------
set CLEAN_BUILD=0
set FORCE_RECREATE=0
set RUN_MIGRATIONS=0
set RUN_COLLECTSTATIC=0
set RUN_CHECK=0
set SKIP_BUILD=0
set SHOW_HELP=0

:parse_args
if "%~1"=="" goto after_args
if /I "%~1"=="--clean"         set CLEAN_BUILD=1& shift /1 & goto parse_args
if /I "%~1"=="--recreate"      set FORCE_RECREATE=1& shift /1 & goto parse_args
if /I "%~1"=="--migrate"       set RUN_MIGRATIONS=1& shift /1 & goto parse_args
if /I "%~1"=="--collectstatic" set RUN_COLLECTSTATIC=1& shift /1 & goto parse_args
if /I "%~1"=="--check"         set RUN_CHECK=1& shift /1 & goto parse_args
if /I "%~1"=="--skip-build"    set SKIP_BUILD=1& shift /1 & goto parse_args
if /I "%~1"=="--help" (
    set SHOW_HELP=1
    goto show_help
)
echo [%time:~0,8%] ❌ Flag desconhecida: %~1
echo.
goto show_help
:after_args

REM ---------- Verificar diretório ----------
if not exist "docker-compose.yml" (
    if not exist "docker-compose.yaml" (
        call :error "Arquivo docker-compose.yml não encontrado!"
        echo    Execute este script do diretório do projeto ViewCongresso.
        exit /b 1
    )
)

REM ---------- Detecta docker compose CLI ----------
call :log "Detectando Docker Compose..."
docker compose version >NUL 2>&1
if %ERRORLEVEL%==0 (
    set "COMPOSE=docker compose"
    call :success "Usando: docker compose"
) else (
    docker-compose version >NUL 2>&1
    if %ERRORLEVEL%==0 (
        set "COMPOSE=docker-compose"
        call :success "Usando: docker-compose"
    ) else (
        call :error "Nem 'docker compose' nem 'docker-compose' encontrados no PATH."
        echo    Instale o Docker Desktop: https://www.docker.com/products/docker-desktop/
        exit /b 1
    )
)

REM ---------- Verificar se Docker está rodando ----------
docker info >NUL 2>&1
if not %ERRORLEVEL%==0 (
    call :error "Docker não está rodando!"
    echo    Inicie o Docker Desktop antes de continuar.
    exit /b 1
)

REM ---------- Build (opcional) ----------
if "%SKIP_BUILD%"=="0" (
    echo.
    echo ==========================================
    echo 🔨 BUILD DAS IMAGENS
    echo ==========================================
    
    if "%CLEAN_BUILD%"=="1" (
        call :log "Build limpo (sem cache)..."
        %COMPOSE% build --no-cache --pull web
    ) else (
        call :log "Build incremental (com cache)..."
        %COMPOSE% build web
    )
    
    if not %ERRORLEVEL%==0 (
        call :error "Falha no build das imagens!"
        exit /b 1
    )
    call :success "Build concluído"
) else (
    call :log "⏭️  Pulando build (--skip-build)"
)

REM ---------- Subir serviços ----------
echo.
echo ==========================================
echo 🚀 SUBINDO SERVIÇOS
echo ==========================================

set UPS_ARGS=-d
if "%FORCE_RECREATE%"=="1" (
    set UPS_ARGS=-d --force-recreate
    call :log "Recriando containers..."
)

call :log "Iniciando banco de dados..."
%COMPOSE% up -d db

call :log "Aguardando inicialização do banco..."
timeout /t 10 /nobreak >NUL

call :log "Iniciando serviços web, nginx e certbot..."
%COMPOSE% up %UPS_ARGS% web nginx certbot

REM ---------- Aguardar inicialização ----------
echo.
echo ==========================================
echo ⏳ AGUARDANDO INICIALIZAÇÃO
echo ==========================================

call :log "Aguardando serviços ficarem saudáveis..."
timeout /t 30 /nobreak >NUL

REM ---------- Verificar status ----------
call :log "Verificando status dos serviços..."
%COMPOSE% ps | findstr "Exit" >NUL
if %ERRORLEVEL%==0 (
    call :warn "Algum container falhou. Verifique os logs:"
    %COMPOSE% ps --all
    echo.
)

REM ---------- Passos opcionais ----------
if "%RUN_MIGRATIONS%"=="1" (
    echo.
    echo ==========================================
    echo 🗃️  MIGRAÇÕES DJANGO
    echo ==========================================
    
    call :log "Executando migrações..."
    %COMPOSE% exec -T web python manage.py migrate --noinput
    if %ERRORLEVEL%==0 (
        call :success "Migrações aplicadas"
    ) else (
        call :warn "Migrações falharam (pode já estar atualizado)"
    )
)

if "%RUN_COLLECTSTATIC%"=="1" (
    echo.
    echo ==========================================
    echo 📁 COLETAR ARQUIVOS ESTÁTICOS
    echo ==========================================
    
    call :log "Coletando arquivos estáticos..."
    %COMPOSE% exec -T web python manage.py collectstatic --noinput --clear
    if %ERRORLEVEL%==0 (
        call :success "Arquivos estáticos coletados"
    ) else (
        call :warn "Collectstatic falhou"
    )
)

if "%RUN_CHECK%"=="1" (
    echo.
    echo ==========================================
    echo 🔍 VERIFICAÇÃO DE SEGURANÇA
    echo ==========================================
    
    call :log "Executando check --deploy..."
    %COMPOSE% exec -T web python manage.py check --deploy
    if %ERRORLEVEL%==0 (
        call :success "Verificações de segurança passaram"
    ) else (
        call :warn "Verificações encontraram problemas"
    )
)

REM ---------- Limpeza ----------
echo.
echo ==========================================
echo 🧹 LIMPEZA
echo ==========================================

call :log "Removendo containers parados..."
docker container prune -f >NUL 2>&1

call :log "Removendo imagens não utilizadas..."
docker image prune -af >NUL 2>&1

REM ---------- Resumo final ----------
echo.
echo ==========================================
echo 📊 RESUMO DO DEPLOY
echo ==========================================

call :log "Status dos serviços:"
echo.
%COMPOSE% ps
echo.

call :log "Últimos logs do web:"
echo ==========================================
%COMPOSE% logs --tail=30 web 2>NUL
echo ==========================================

echo.
echo ==========================================
echo ✅ DEPLOY CONCLUÍDO COM SUCESSO!
echo ==========================================
echo.
call :success "Aplicação disponível em: https://api.viewcongresso.com.br"
echo.
echo 📌 COMANDOS ÚTEIS:
echo    Ver logs:            %COMPOSE% logs -f web
echo    Acessar shell:       %COMPOSE% exec web bash
echo    Ver status:          %COMPOSE% ps
echo.
echo 🛠️  PRÓXIMO DEPLOY:
echo    %~nx0 --skip-build
echo    %~nx0 --clean --recreate
echo    %~nx0 --migrate --collectstatic
echo.
echo ==========================================

REM ---------- Pausa final (opcional) ----------
if "%~1"=="" (
    timeout /t 5 >NUL
)

exit /b 0

:show_help
echo.
echo ==========================================
echo 📖 AJUDA: %~nx0
echo ==========================================
echo.
echo Uso: %~nx0 [OPÇÕES]
echo.
echo Opções:
echo   --clean         Build limpo (sem cache)
echo   --recreate      Recriar containers
echo   --migrate       Executar migrações Django
echo   --collectstatic Coletar arquivos estáticos
echo   --check         Executar check --deploy
echo   --skip-build    Pular build (apenas restart)
echo   --help          Mostrar esta ajuda
echo.
echo Exemplos:
echo   %~nx0 --clean --recreate           ^(deploy completo^)
echo   %~nx0 --migrate --collectstatic    ^(apenas atualizações^)
echo   %~nx0 --skip-build                 ^(restart rápido^)
echo.
echo ==========================================
if "%SHOW_HELP%"=="1" (
    pause
    exit /b 0
)
exit /b 1