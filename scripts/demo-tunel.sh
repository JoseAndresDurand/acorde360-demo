#!/usr/bin/env bash
# Un comando: levanta Odoo, crea la base acorde360 si no existe y abre un túnel público de Cloudflare.
# Uso (en el Codespace): bash scripts/demo-tunel.sh
set -euo pipefail
cd "$(dirname "$0")/.."
export COMPOSE_FILE="docker-compose.yml:.devcontainer/compose.codespace.yml"
BASE=acorde360
LOG=/tmp/cloudflared.log

[ -f config/odoo.conf ] || bash scripts/codespace-preparar.sh

echo "1/4 · Levantando PostgreSQL…"
docker compose up -d --wait db

if [ -z "$(docker compose exec -T db psql -U odoo -d postgres -Atc "select 1 from pg_database where datname='$BASE'")" ]; then
  echo "2/4 · Creando la base $BASE con el escenario (unos minutos la primera vez)…"
  docker compose run --rm -T odoo odoo -d "$BASE" -i ong_demo_datos --load-language=es_PE --stop-after-init

  # El admin creado por consola entra con la contraseña "admin": se reemplaza por una al azar.
  openssl rand -hex 12 > secrets/admin_password.txt
  docker compose run --rm -T odoo odoo shell -d "$BASE" --no-http <<PY
env.ref("base.user_admin").password = "$(cat secrets/admin_password.txt)"
env["res.users"].search([]).write({"lang": "es_PE"})
env.cr.commit()
PY
else
  echo "2/4 · La base $BASE ya existe."
fi

echo "3/4 · Levantando Odoo…"
docker compose up -d odoo
until curl -fsS -o /dev/null http://127.0.0.1:8069/web/health; do sleep 2; done

echo "4/4 · Abriendo el túnel…"
pkill -f "cloudflared tunnel --url" 2>/dev/null || true
nohup cloudflared tunnel --no-autoupdate --url http://127.0.0.1:8069 >"$LOG" 2>&1 &
URL=""
for _ in $(seq 1 30); do
  URL=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' "$LOG" | head -1 || true)
  [ -n "$URL" ] && break
  sleep 1
done
[ -n "$URL" ] || { echo "No salió el enlace. Revisa $LOG"; exit 1; }

cat <<MSG

  Odoo-Simulador en línea:  $URL
  El cliente entra con un clic: elige su rol en la portada, sin contraseña.
  Acceso técnico: $URL/web/login?acceso=tecnico
  Usuario: admin   Contraseña: cat secrets/admin_password.txt

  El enlace dura mientras este Codespace esté encendido. Para cerrarlo: pkill cloudflared
MSG
