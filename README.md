# GAMBLER

Roboadvisor que busca cuotas favorables al apostador en **Kirolbet** y **Retabet**
y avisa por **Telegram**.

## Cómo funciona

1. **Lectores de cuotas** (`gambler/`)
   - `retabet.py`: lee las cuotas de la web de Retabet con un navegador real (Playwright).
     Solo funciona desde una IP española.
   - `kirolbet.py`: pendiente (Kirolbet bloquea navegadores automatizados).
   - `pinnacle.py`: cuotas de Pinnacle con The Odds API (gratis, 500 créditos/mes).
     Pinnacle sirve de referencia de la probabilidad real.
2. **Detector** de value bets y surebets: pendiente.
3. **Bot de Telegram**: pendiente.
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
