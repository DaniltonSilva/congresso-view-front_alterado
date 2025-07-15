FROM python:3.11-slim-bullseye

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/home/appuser/.local/bin:$PATH"

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash netcat-openbsd gcc libpq-dev postgresql-client curl \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# Criar usuário
RUN useradd -m appuser

# Copiar e instalar como root
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt

COPY . .

# (Opcional, redundante se já tiver usado chmod no host)
RUN chmod +x /app/entrypoint.prod.sh

# Trocar usuário
USER appuser

EXPOSE 8000

CMD ["bash", "/app/entrypoint.prod.sh"]