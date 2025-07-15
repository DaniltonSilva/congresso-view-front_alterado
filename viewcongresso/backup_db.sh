#!/bin/bash

# Script de Backup para o PostgreSQL no Docker
DATA=$(date +"%Y-%m-%d_%H-%M")
BACKUP_DIR="./backups"
DB_CONTAINER="viewcongresso-db-1"

mkdir -p $BACKUP_DIR

docker exec $DB_CONTAINER pg_dump -U $POSTGRES_USER $POSTGRES_DB > $BACKUP_DIR/backup_$DATA.sql

echo "Backup concluído em $BACKUP_DIR/backup_$DATA.sql"