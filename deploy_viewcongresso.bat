@echo off
echo ==========================================
echo 🚀 Parando e limpando containers antigos...
echo ==========================================
docker-compose down -v

echo.
echo ==========================================
echo 🛠️ Iniciando novo build dos containers...
echo ==========================================
docker-compose up --build -d

echo.
echo ==========================================
echo ⏳ Aguardando 10 segundos para o banco iniciar...
echo ==========================================
timeout /t 10 /nobreak

echo.
echo ==========================================
echo 🗂️ Aplicando migrações Django...
echo ==========================================
docker-compose exec web python manage.py migrate

echo.
echo ==========================================
echo 📦 Coletando arquivos estáticos do Django...
echo ==========================================
docker-compose exec web python manage.py collectstatic --noinput

echo.
echo ==========================================
echo ✅ Sistema iniciado com sucesso!
echo 🌐 Acesse: http://localhost:8000
echo ==========================================
pause
