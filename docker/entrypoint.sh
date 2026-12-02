#!/bin/sh
set -e

echo "==> Aplicando migraciones de base de datos"
python manage.py migrate --noinput

echo "==> Recopilando archivos estáticos"
python manage.py collectstatic --noinput

exec "$@"
