#!/bin/bash

echo "==> Atualizando pacotes..."
apt update && apt upgrade -y

echo "==> Instalando PostgreSQL..."
apt install -y postgresql postgresql-contrib

echo "==> Iniciando serviço PostgreSQL..."
systemctl enable postgresql
systemctl start postgresql

echo "==> Criando banco de dados e usuário para o Django..."

# Defina os nomes e senhas abaixo
DB_NAME="viewcongresso"
DB_USER="danilton"
DB_PASSWORD="sua_senha_forte_aqui"

# Rodando comandos no PostgreSQL como usuário postgres
sudo -u postgres psql <<EOF
-- Criação do banco e usuário
CREATE DATABASE $DB_NAME;
CREATE USER $DB_USER WITH PASSWORD '$DB_PASSWORD';

-- Dando permissões
ALTER ROLE $DB_USER SET client_encoding TO 'utf8';
ALTER ROLE $DB_USER SET default_transaction_isolation TO 'read committed';
ALTER ROLE $DB_USER SET timezone TO 'America/Sao_Paulo';

GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $DB_USER;
EOF

echo "==> Banco '$DB_NAME' e usuário '$DB_USER' criados com sucesso."

echo "==> Liberação de conexões locais..."
sed -i "s/^#listen_addresses = .*/listen_addresses = '*'/" /etc/postgresql/*/main/postgresql.conf

# Adiciona permissão local no pg_hba.conf
echo "host    all             all             127.0.0.1/32            md5" >> /etc/postgresql/*/main/pg_hba.conf

echo "==> Reiniciando PostgreSQL..."
systemctl restart postgresql

echo "==> PostgreSQL configurado!"