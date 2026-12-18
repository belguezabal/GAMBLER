# GAMBLER

Roboadvisor que busca cuotas favorables al apostador en **Kirolbet** y **Retabet**
y avisa por **Telegram**.

## Cómo funciona

1. **Lectores de cuotas** (`gambler/`)
   - `retabet.py`: lee las cuotas de la web de Retabet con un navegador real (Playwright).
     Solo funciona desde una IP española.
   - Kirolbet: aparcado por ahora (su antibots bloquea servidores y navegadores automatizados).
   - `pinnacle.py`: cuotas de Pinnacle con The Odds API (gratis, 500 créditos/mes).
     Pinnacle sirve de referencia de la probabilidad real.
2. **Detector** (`detector.py`): value bets comparando con Pinnacle sin margen, y surebets
   entre casas (aparecerán cuando haya más de una casa).
3. **Alertas por Telegram** (`telegram.py`), orquestado por `main.py`.
4. **Despliegue** gratuito en un servidor en España: pendiente.

## Puesta en marcha (en tu ordenador)

```bash
python -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

# Cuotas de Retabet de la Serie A
python -m gambler.retabet soccer_italy_serie_a

# Tests (no necesitan internet)
python -m pytest
```

Para Pinnacle crea una clave gratuita en https://the-odds-api.com y guárdala en la
variable de entorno `ODDS_API_KEY` (nunca en el código).

## Configuración (variables de entorno)

| Variable | Qué es |
|---|---|
| `ODDS_API_KEY` | Clave gratuita de https://the-odds-api.com |
| `TELEGRAM_BOT_TOKEN` | Token del bot: en Telegram habla con @BotFather, `/newbot` |
| `TELEGRAM_CHAT_ID` | Tu id: escribe algo a tu bot y abre `https://api.telegram.org/bot<TOKEN>/getUpdates` |
| `MIN_EV` | Valor mínimo para avisar (por defecto `0.03` = 3 %) |

Una pasada completa (leer, detectar y avisar):

```bash
python -m gambler.main
```

Cada pasada consulta una liga (van rotando) y gasta 2 créditos de The Odds API.
Con 500 créditos al mes, lánzala como mucho cada 3 horas.
