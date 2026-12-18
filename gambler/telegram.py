"""Envío de alertas por Telegram.

Configuración (variables de entorno, nunca en el código):
  TELEGRAM_BOT_TOKEN  el token que te da @BotFather al crear el bot
  TELEGRAM_CHAT_ID    tu id de chat (escribe a tu bot y abre
                      https://api.telegram.org/bot<TOKEN>/getUpdates para verlo)
"""

import os

import requests

from .detector import SureBet, ValueBet

_MARKET_NAMES = {"1x2": "1X2", "ganador": "Ganador", "totales": "Más/menos", "doble_oport": "Doble oportunidad"}
_SEL_NAMES = {"over": "Más de", "under": "Menos de"}


def _sel_text(q) -> str:
    if q.market == "totales":
        return f"{_SEL_NAMES[q.selection]} {q.line:g}"
    return q.selection


def format_value_bet(v: ValueBet) -> str:
    q = v.quote
    when = f"{q.start:%d/%m %H:%M}" if q.start else ""
    return (
        f"💡 VALUE BET +{v.ev:.1%}\n"
        f"{q.home} - {q.away}  {when}\n"
        f"{_MARKET_NAMES.get(q.market, q.market)}: {_sel_text(q)}\n"
        f"{q.bookmaker.capitalize()} paga {q.odds:.2f} (cuota justa {v.fair_odds:.2f})\n"
        f"{q.url or ''}"
    ).strip()


def format_surebet(s: SureBet) -> str:
    q0 = s.legs[0]
    lines = [f"🎯 SUREBET +{s.profit:.2%}", f"{q0.home} - {q0.away}", "Reparto para 100 €:"]
    for q, stake in zip(s.legs, s.stakes):
        lines.append(f"  {_sel_text(q)} @ {q.odds:.2f} en {q.bookmaker.capitalize()}: {stake:.2f} €")
    return "\n".join(lines)


def send(text: str, token: str | None = None, chat_id: str | None = None) -> None:
    token = token or os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = chat_id or os.environ["TELEGRAM_CHAT_ID"]
    resp = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
        timeout=30,
    )
    resp.raise_for_status()
