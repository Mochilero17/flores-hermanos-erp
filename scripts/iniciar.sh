#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
docker info >/dev/null
umask 077
if [ ! -f .env ]; then printf 'DB_PASSWORD=%s\n' "$(openssl rand -hex 24)" > .env; fi
if [ ! -f odoo.conf ]; then sed "s/CAMBIAR_POR_OTRA_CLAVE_ALEATORIA/$(openssl rand -hex 24)/" odoo.conf.example > odoo.conf; fi
if grep -q CAMBIAR_ .env odoo.conf; then echo 'Cambia las claves de ejemplo.' >&2; exit 1; fi
# Odoo runs as a nonroot container user; allow reading the bind-mounted config.
chmod 644 odoo.conf
docker compose config --quiet
docker compose up -d
docker compose ps
printf '%s\n' 'Abre http://localhost:8069 y sigue README.md. Clave maestra: admin_passwd en odoo.conf.'
