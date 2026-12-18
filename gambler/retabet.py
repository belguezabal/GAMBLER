"""Lector de cuotas de Retabet (apuestas.retabet.es).

Retabet no tiene API pública: las cuotas vienen en el HTML de cada página de
liga. La web tiene una protección antibots (F5 "TSPD") que exige ejecutar
JavaScript, por eso la descarga se hace con un navegador real (Playwright).
Además solo responde a IP españolas.

Separamos dos funciones para poder probar sin conexión:
  - parse_league_html(html): convierte el HTML en una lista de Quote.
  - fetch_league_html(url):  descarga el HTML con Playwright.
"""

import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from .models import Quote

BASE_URL = "https://apuestas.retabet.es"
MADRID = ZoneInfo("Europe/Madrid")

# Rutas de liga en Retabet, con la misma clave que usa The Odds API
# para poder cruzarlas con Pinnacle (gambler/pinnacle.py).
# Se amplía copiando la ruta que aparece en la web de Retabet.
LEAGUES = {
    "soccer_spain_la_liga": "/deportes/futbol/espana/laliga/1",
    "soccer_spain_segunda_division": "/deportes/futbol/espana/segunda-division/2",
    "soccer_epl": "/deportes/futbol/inglaterra/premier-league/6",
    "soccer_italy_serie_a": "/deportes/futbol/italia/serie-a/7",
    "soccer_germany_bundesliga": "/deportes/futbol/alemania/bundesliga/8",
    "soccer_uefa_champs_league": "/deportes/futbol/europa/champions-league/10",
    "soccer_uefa_europa_league": "/deportes/futbol/europa/uefa-europa-league/11",
    "basketball_euroleague": "/deportes/baloncesto/europa/euroliga/83",
}

_TOTAL_RE = re.compile(r"^([+-])\s*de\s*([\d,\.]+)$")


def _to_float(text: str) -> float:
    """'3,21' -> 3.21"""
    return float(text.strip().replace(".", "").replace(",", "."))


def _parse_start(day_text: str, time_text: str, today: date) -> datetime | None:
    """Convierte 'Hoy'/'Mañana'/'20/12' + '18:30' en un datetime de Madrid."""
    day_text = day_text.strip().lower()
    try:
        hour, minute = (int(x) for x in time_text.strip().split(":"))
    except ValueError:
        return None

    if day_text == "hoy":
        d = today
    elif day_text in ("mañana", "manana"):
        d = today + timedelta(days=1)
    else:
        m = re.match(r"^(\d{1,2})/(\d{1,2})$", day_text)
        if not m:
            return None
        day, month = int(m.group(1)), int(m.group(2))
        year = today.year
        # Si el mes ya pasó, es del año siguiente (p. ej. hoy es diciembre y pone 02/01).
        if month < today.month:
            year += 1
        d = date(year, month, day)
    return datetime(d.year, d.month, d.day, hour, minute, tzinfo=MADRID)


def _classify(option: str, n_options: int) -> tuple[str, str, float | None] | None:
    """Traduce el texto de una opción a (mercado, selección, línea)."""
    option = option.strip()
    if option in ("1X", "X2", "12"):
        return "doble_oport", option, None
    if option in ("1", "X", "2"):
        return ("1x2" if n_options == 3 else "ganador"), option, None
    m = _TOTAL_RE.match(option)
    if m:
        sel = "over" if m.group(1) == "+" else "under"
        return "totales", sel, _to_float(m.group(2))
    return None  # mercado que todavía no entendemos: se ignora


def parse_league_html(html: str, today: date | None = None) -> list[Quote]:
    """Extrae todas las cuotas de una página de liga de Retabet."""
    today = today or datetime.now(MADRID).date()
    soup = BeautifulSoup(html, "html.parser")
    quotes: list[Quote] = []

    for ev in soup.select("li.jev.event__item"):
        names = [s.get_text(strip=True) for s in ev.select(".event__players-name span")]
        if len(names) != 2:
            continue
        home, away = names
        day = ev.select_one(".event__day")
        hour = ev.select_one(".event__time")
        start = _parse_start(day.get_text(), hour.get_text(), today) if day and hour else None
        url = BASE_URL + ev.get("data-u", "")

        for column in ev.select("ul.bets__option-list"):
            boxes = column.select("li.betbox")
            for box in boxes:
                opt = box.select_one(".betbox__option")
                odd = box.select_one(".betbox__odd")
                if not opt or not odd:
                    continue
                kind = _classify(opt.get_text(), len(boxes))
                if kind is None:
                    continue
                market, selection, line = kind
                try:
                    odds = _to_float(odd.get_text())
                except ValueError:
                    continue  # cuota suspendida o vacía
                quotes.append(
                    Quote(
                        bookmaker="retabet",
                        event_id=ev.get("data-i", ""),
                        home=home,
                        away=away,
                        start=start,
                        market=market,
                        selection=selection,
                        odds=odds,
                        line=line,
                        url=url,
                    )
                )
    return quotes


def fetch_league_html(paths: list[str], headless: bool = True) -> dict[str, str]:
    """Descarga varias páginas de liga con un único navegador.

    Devuelve {ruta: html}. Necesita `pip install playwright` y
    `playwright install chromium`, y una IP española.
    """
    from playwright.sync_api import sync_playwright  # import aquí para que los tests no lo necesiten

    pages: dict[str, str] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(locale="es-ES", timezone_id="Europe/Madrid")
        page = context.new_page()
        for path in paths:
            page.goto(BASE_URL + path, wait_until="domcontentloaded", timeout=60_000)
            # Espera a que aparezcan los partidos (pasa el reto antibots primero).
            try:
                page.wait_for_selector("li.jev.event__item", timeout=30_000)
            except Exception:
                pass  # liga sin partidos o bloqueo: se devuelve lo que haya
            pages[path] = page.content()
        browser.close()
    return pages


def fetch_quotes(league_keys: list[str] | None = None) -> list[Quote]:
    """Descarga y parsea las ligas indicadas (por defecto, todas las de LEAGUES)."""
    keys = league_keys or list(LEAGUES)
    htmls = fetch_league_html([LEAGUES[k] for k in keys])
    quotes: list[Quote] = []
    for html in htmls.values():
        quotes.extend(parse_league_html(html))
    return quotes


if __name__ == "__main__":
    # Prueba rápida desde casa:  python -m gambler.retabet soccer_italy_serie_a
    import sys

    for q in fetch_quotes(sys.argv[1:] or None):
        linea = f" {q.line}" if q.line is not None else ""
        print(f"{q.start:%d/%m %H:%M}  {q.home} - {q.away}  {q.market}{linea} {q.selection}: {q.odds}")
