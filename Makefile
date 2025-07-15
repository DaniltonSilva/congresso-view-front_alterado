# Makefile - comandos úteis para desenvolvimento e produção do ViewCongresso

# ⚙️ Variáveis
PROJECT_NAME=viewcongresso
COMPOSE=docker-compose

# 🔧 Inicializar serviços
up:
	$(COMPOSE) up -d --build

# 🧹 Encerrar serviços
down:
	$(COMPOSE) down

# 🚀 Acessar container web
bash:
	$(COMPOSE) exec web bash

# 🔄 Aplicar migrações do Django
migrate:
	$(COMPOSE) exec web python manage.py migrate

# 🧬 Criar superusuário (interativo)
createsuperuser:
	$(COMPOSE) exec web python manage.py createsuperuser

# 🧼 Coletar arquivos estáticos
collectstatic:
	$(COMPOSE) exec web python manage.py collectstatic --noinput

# 📂 Acompanhar logs do container web
logs:
	$(COMPOSE) logs -f web

# 🐳 Ver containers rodando
ps:
	docker ps