"""Cuotas de Pinnacle a través de The Odds API (plan gratuito).

Pinnacle es la referencia de "probabilidad real": tiene márgenes muy bajos y
no limita a los ganadores, así que su cuota sin margen se usa para saber si
Kirolbet o Retabet pagan de más.

Coste en créditos (plan gratuito = 500 créditos/mes):
  cada llamada cuesta (nº de mercados) x (nº de regiones).
  Aquí pedimos 1 región ("eu") y como mucho 2 mercados (h2h, totals),
  así que cada liga cuesta 1-2 créditos.

La clave se lee de la variable de entorno ODDS_API_KEY (nunca en el código).
"""

import os
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

from .models import Quote

API_URL = "https://api.the-odds-api.com/v4/sports/{sport}/odds"
MADRID = ZoneInfo("Europe/Madrid")


def fetch_raw(sport: str, markets: str = "h2h,totals", api_key: str | None = None) -> tuple[list, dict]:
    """Llama a The Odds API. Devuelve (datos, info_de_créditos)."""
    api_key = api_key or os.environ["ODDS_API_KEY"]
    resp = requests.get(
        API_URL.format(sport=sport),
        params={
            "apiKey": api_key,
            "regions": "eu",
            "bookmakers": "pinnacle",
            "markets": markets,
            "oddsFormat": "decimal",
        },
        timeout=30,
    )
    resp.raise_for_status()
    credits = {
        "usados": resp.headers.get("x-requests-used"),
        "restantes": resp.headers.get("x-requests-remaining"),
    }
    return resp.json(), credits


def parse(events: list) -> list[Quote]:
    """Convierte la respuesta JSON de The Odds API en Quote."""
    quotes: list[Quote] = []
    for ev in events:
        home, away = ev["home_team"], ev["away_team"]
        start = datetime.fromisoformat(ev["commence_time"].replace("Z", "+00:00")).astimezone(MADRID)
        for bm in ev.get("bookmakers", []):
            for mk in bm.get("markets", []):
                outcomes = mk.get("outcomes", [])
                for out in outcomes:
                    if mk["key"] == "h2h":
                        if out["name"] == home:
                            sel = "1"
                        elif out["name"] == away:
                            sel = "2"
                        else:
                            sel = "X"
                        market = "1x2" if len(outcomes) == 3 else "ganador"
                        line = None
                    elif mk["key"] == "totals":
                        market = "totales"
                        sel = "over" if out["name"].lower() == "over" else "under"
                        line = float(out["point"])
                    else:
                        continue
                    quotes.append(
                        Quote(
                            bookmaker=bm["key"],
                            event_id=ev["id"],
                            home=home,
                            away=away,
                            start=start,
                            market=market,
                            selection=sel,
                            odds=float(out["price"]),
                            line=line,
                        )
                    )
    return quotes


def fetch_quotes(sport: str, api_key: str | None = None) -> list[Quote]:
    data, credits = fetch_raw(sport, api_key=api_key)
    print(f"[pinnacle] {sport}: {len(data)} partidos, créditos restantes {credits['restantes']}")
    return parse(data)
