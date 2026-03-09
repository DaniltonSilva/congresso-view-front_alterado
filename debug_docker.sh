#!/bin/bash
# debug_docker.sh

echo "🔍 Debug do Docker Compose..."

# 1. Pare tudo
docker compose down

# 2. Construa novamente
echo "🛠️  Reconstruindo imagem..."
docker compose build --no-cache web

# 3. Inicie apenas o web sem healthcheck
echo "🚀 Iniciando container sem healthcheck..."
docker compose run --rm --service-ports web bash -c "
  echo '📦 Instalando curl se necessário...'
  apt-get update && apt-get install -y curl
  
  echo '🔧 Executando entrypoint...'
  /app/entrypoint.sh gunicorn viewcongresso.wsgi:application --bind 0.0.0.0:8000 &
  
  echo '⏳ Aguardando 10 segundos...'
  sleep 10
  
  echo '🔍 Testando aplicação...'
  curl -f http://localhost:8000/ || echo '❌ Falha no curl'
  
  echo '📊 Status dos processos:'
  ps aux | grep -E '(gunicorn|python)'
  
  echo '🌐 Portas abertas:'
  netstat -tlnp
  
  echo '📁 Logs disponíveis:'
  ls -la /app/logs/ 2>/dev/null || echo 'Sem diretório logs'
  
  # Mantém container rodando
  tail -f /dev/null
"