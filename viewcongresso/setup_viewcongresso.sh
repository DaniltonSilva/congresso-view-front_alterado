# SCRIPT DE INICIALIZAÇÃO DO VIEWCONGRESSO
cd /var/www/viewcongresso

echo "⏳ Baixando arquivos compactados..."

# Baixar o pacote completo do ViewCongresso de backup gerado
curl -O https://arquivos-servidor-simulados.com/viewcongresso.tar.gz

echo "📂 Extraindo arquivos..."

tar -xzvf viewcongresso.tar.gz

echo "🛠️ Ajustando permissões..."

chmod -R 755 /var/www/viewcongresso

echo "✅ Sistema ViewCongresso instalado!"
echo "Agora rode: docker-compose up --build -d"