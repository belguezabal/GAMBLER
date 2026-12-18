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
4. **Ejecución en tu ordenador Windows** cada 3 horas con el Programador de tareas
   (`deploy/instalar_windows.ps1`).

## Instalación en Windows

1. Instala Python 3.11 o superior desde https://www.python.org (marca "Add python.exe to PATH").
2. Descarga el proyecto (botón verde "Code" > "Download ZIP" en GitHub, o `git clone`).
3. Abre PowerShell en la carpeta del proyecto y ejecuta:

   ```powershell
   powershell -ExecutionPolicy Bypass -File deploy\instalar_windows.ps1
   ```

   Instala todo, te abre el fichero `.env` para que pongas tus claves y programa la
   tarea "GAMBLER roboadvisor" cada 3 horas (solo corre con el ordenador encendido).

Prueba manual: `.venv\Scripts\python.exe -m gambler.main`
Tests (no necesitan internet): `.venv\Scripts\python.exe -m pytest`

## Configuración (fichero `.env`)

| Variable | Qué es |
|---|---|
| `ODDS_API_KEY` | Clave gratuita de https://the-odds-api.com |
| `TELEGRAM_BOT_TOKEN` | Token del bot: en Telegram habla con @BotFather, `/newbot` |
| `TELEGRAM_CHAT_ID` | Tu id: escribe algo a tu bot y abre `https://api.telegram.org/bot<TOKEN>/getUpdates` |
| `MIN_EV` | Valor mínimo para avisar (por defecto `0.03` = 3 %) |

Cada pasada consulta una liga (van rotando) y gasta 2 créditos de The Odds API.
Con 500 créditos al mes, no la lances más de una vez cada 3 horas.
