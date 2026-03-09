# Usando uma imagem leve do Python
FROM python:3.12-slim

# Impede que o Python gere arquivos .pyc e permite logs em tempo real
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Diretório de trabalho dentro do container
WORKDIR /app

# Instala dependências do sistema
# netcat-openbsd é necessário para o script entrypoint.sh (comando nc)
# libpq-dev e gcc são necessários para o driver do Postgres (psycopg2)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    netcat-openbsd \
    curl \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# Instala as dependências do Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o projeto
COPY . .

# Garante permissão de execução para os scripts
RUN sed -i 's/\r$//' entrypoint.sh start.sh \
    && chmod +x entrypoint.sh start.sh

# Expõe a porta que o Gunicorn vai rodar
EXPOSE 8000

# Define o entrypoint
ENTRYPOINT ["/app/entrypoint.sh"]