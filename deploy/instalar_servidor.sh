#!/usr/bin/env bash
# Instala el robot en un servidor Ubuntu (p. ej. Oracle Cloud Always Free, región Madrid).
# Uso, ya conectado al servidor por SSH:
#   git clone -b paso-1-lectores https://github.com/belguezabal/gambler.git
#   cd gambler && bash deploy/instalar_servidor.sh
set -euo pipefail

sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip git

python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install --with-deps chromium

# Fichero de configuración con tus claves (solo lo puede leer tu usuario).
if [ ! -f .env ]; then
  cat > .env <<'CONF'
ODDS_API_KEY=pon_aqui_tu_clave
TELEGRAM_BOT_TOKEN=pon_aqui_tu_token
TELEGRAM_CHAT_ID=pon_aqui_tu_chat_id
MIN_EV=0.03
CONF
  chmod 600 .env
  echo ">> Edita el fichero .env con tus claves:  nano .env"
fi

# Programa una pasada cada 3 horas (cabe en los 500 créditos/mes de The Odds API).
DIR="$(pwd)"
LINE="0 */3 * * * cd $DIR && set -a && . ./.env && set +a && .venv/bin/python -m gambler.main >> robot.log 2>&1"
( crontab -l 2>/dev/null | grep -v 'gambler.main' ; echo "$LINE" ) | crontab -
echo ">> Programado cada 3 horas. Prueba manual:"
echo "   set -a && . ./.env && set +a && .venv/bin/python -m gambler.main"
