# 📚 ViewCongresso

Plataforma para gestão de congressos, com suporte a submissão e avaliação de artigos, certificados, pagamentos e painel de controle integrado.

---

## 🚀 Instruções de Deploy com Docker

### Pré-requisitos:
- Docker
- Docker Compose
- Domínio com DNS apontando para o servidor

### Etapas:

```bash
# 1. Clonar o repositório
git clone https://seurepositorio.com/viewcongresso.git
cd viewcongresso

# 2. Copiar o arquivo .env de exemplo e configurar
cp .env.example .env
nano .env

# 3. Construir e iniciar o projeto
make up

# 4. Aplicar migrações
make migrate

# 5. Criar superusuário
make createsuperuser
```

---

## 🌐 HTTPS com Certbot

Se estiver usando um servidor real (com domínio configurado):

```bash
sudo apt update
sudo apt install certbot python3-certbot-nginx

# Gerar certificado gratuito
sudo certbot --nginx -d viewcongresso.com.br -d www.viewcongresso.com.br
```

A renovação automática já será configurada via cron.

---

## 🔧 Comandos úteis

- `make up` — Sobe os containers
- `make down` — Derruba tudo
- `make migrate` — Aplica as migrações do Django
- `make collectstatic` — Coleta arquivos estáticos
- `make logs` — Mostra logs do Gunicorn

---

© Projeto desenvolvido por Danilton Silva — UFU