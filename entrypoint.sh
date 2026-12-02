#!/bin/sh
set -e

echo "[product-service] Aplicando migraciones en base de datos (${DB_ENGINE:-sqlite})..."
python manage.py migrate --noinput

if [ "${SEED_ON_START:-true}" = "true" ]; then
    echo "[product-service] Verificando datos iniciales..."
    python poblar_datos.py
fi

echo "[product-service] Iniciando servidor WSGI: $*"
exec "$@"
