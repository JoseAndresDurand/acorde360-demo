#!/usr/bin/env bash
# Prepara un Codespace recién creado: contraseñas locales, odoo.conf endurecido y cloudflared.
# Lo corre devcontainer.json (postCreateCommand). Se puede repetir sin daño.
set -euo pipefail
cd "$(dirname "$0")/.."

# 1. Contraseña de PostgreSQL (fuera de git).
[ -s secrets/db_password.txt ] || openssl rand -hex 24 > secrets/db_password.txt

# 2. odoo.conf para una URL pública: sin gestor de bases, una sola base y detrás de un proxy.
if [ ! -f config/odoo.conf ]; then
  cp config/odoo.conf.example config/odoo.conf
  sed -i "s/CAMBIAR/$(openssl rand -hex 24)/" config/odoo.conf
  sed -i 's/^list_db = True/list_db = False/' config/odoo.conf
  cat >> config/odoo.conf <<'CONF'

; Codespace con túnel público: solo la base de la demo, y Odoo sabe que va detrás de HTTPS.
dbfilter = ^acorde360$
proxy_mode = True
CONF
fi

# 3. cloudflared desde el repositorio oficial de Cloudflare (paquete firmado).
if ! command -v cloudflared >/dev/null; then
  sudo mkdir -p --mode=0755 /usr/share/keyrings
  curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg | sudo tee /usr/share/keyrings/cloudflare-main.gpg >/dev/null
  echo "deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main" \
    | sudo tee /etc/apt/sources.list.d/cloudflared.list >/dev/null
  sudo apt-get update -qq && sudo apt-get install -y -qq cloudflared
fi

echo "Codespace listo. Para levantar la demo y obtener el enlace: bash scripts/demo-tunel.sh"
