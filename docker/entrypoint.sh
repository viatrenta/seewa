#!/bin/sh
set -e

echo "[seewa] Aplicando migraciones..."
python manage.py migrate --noinput

echo "[seewa] Sembrando integrantes iniciales (idempotente)..."
python manage.py seed_members

echo "[seewa] Sembrando discografía inicial (idempotente)..."
python manage.py seed_discography

echo "[seewa] Sembrando encuestas, torneo y trivia inicial (idempotente)..."
python manage.py seed_engagement

echo "[seewa] Recolectando archivos estáticos..."
python manage.py collectstatic --noinput

echo "[seewa] Iniciando servidor..."
exec "$@"
