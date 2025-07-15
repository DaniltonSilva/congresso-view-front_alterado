# setup_server.sh

#!/bin/bash

set -e  # Para o script se qualquer comando falhar

### Atualizando servidor
apt update && apt upgrade -y

### Instalando pacotes essenciais
apt install -y apt-transport-https ca-certificates curl software-properties-common git ufw

### Instalando Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

### Instalando Docker Compose
curl -L "https://github.com/docker/compose/releases/download/v2.24.5/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

### Verificando instalações
docker --version
docker-compose --version

### Instalando Nginx
apt install -y nginx

### Instalando Certbot (Let's Encrypt)
apt install -y certbot python3-certbot-nginx

### Instalando Fail2ban (proteção contra ataques)
apt install -y fail2ban

### Configurando Firewall
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw enable

### Limpando instaladores temporários
rm -f get-docker.sh

### Mensagem final
echo "\n\n✅ Ambiente do servidor configurado com sucesso!\n"
echo "Agora, clone seu projeto e configure seus containers.\n"
