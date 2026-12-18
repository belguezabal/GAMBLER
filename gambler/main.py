"""Una pasada completa del robot: leer cuotas, detectar y avisar.

Se ejecuta con:  python -m gambler.main
Pensado para lanzarse cada 3 horas con el Programador de tareas de Windows
(ver deploy/instalar_windows.ps1). Las claves se leen del fichero .env.

Para no gastar los 500 créditos/mes de The Odds API, en cada pasada solo se
consulta UNA liga (va rotando) y cada consulta cuesta 2 créditos.
500 créditos / 2 = 250 pasadas al mes, es decir, una pasada cada ~3 horas.
Ajusta la frecuencia del cron para no pasarte.
"""

import json
import os
from pathlib import Path

from . import pinnacle, retabet, telegram
from .detector import find_surebets, find_value_bets

ROOT = Path(__file__).resolve().parent.parent


def _load_env(path: Path = ROOT / ".env") -> None:
    """Lee el fichero .env (CLAVE=valor por línea) y lo pasa a variables de entorno."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


_load_env()
STATE = Path(os.environ.get("GAMBLER_STATE", ROOT / "state.json"))
MIN_EV = float(os.environ.get("MIN_EV", "0.03"))  # 3 %


def _load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"next_league": 0, "sent": []}


def run() -> None:
    state = _load_state()
    leagues = list(retabet.LEAGUES)
    league = leagues[state["next_league"] % len(leagues)]
    state["next_league"] += 1

    soft = retabet.fetch_quotes([league])
    sharp = pinnacle.fetch_quotes(league)
    print(f"[main] {league}: {len(soft)} cuotas Retabet, {len(sharp)} cuotas Pinnacle")

    alerts: list[tuple[str, str]] = []
    for v in find_value_bets(soft, sharp, min_ev=MIN_EV):
        key = f"vb|{v.quote.event_id}|{v.quote.market}|{v.quote.line}|{v.quote.selection}|{v.quote.odds}"
        alerts.append((key, telegram.format_value_bet(v)))
    for s in find_surebets(soft):  # con más casas (Kirolbet) aquí aparecerán surebets
        key = "sb|" + "|".join(f"{q.bookmaker}{q.event_id}{q.selection}{q.odds}" for q in s.legs)
        alerts.append((key, telegram.format_surebet(s)))

    sent = set(state["sent"])
    new = 0
    for key, text in alerts:
        if key in sent:
            continue  # ya avisado antes con la misma cuota
        telegram.send(text)
        sent.add(key)
        new += 1
    state["sent"] = list(sent)[-2000:]
    STATE.write_text(json.dumps(state))
    print(f"[main] {len(alerts)} oportunidades, {new} alertas nuevas enviadas")


if __name__ == "__main__":
    run()
