from datetime import datetime
from zoneinfo import ZoneInfo

from gambler.detector import SureBet, ValueBet
from gambler.models import Quote
from gambler.telegram import format_surebet, format_value_bet

T = datetime(2026, 12, 18, 18, 30, tzinfo=ZoneInfo("Europe/Madrid"))


def test_formato_value_bet():
    q = Quote("retabet", "1", "Frosinone", "Lazio", T, "totales", "over", 2.10, 2.5, "https://x")
    txt = format_value_bet(ValueBet(q, fair_odds=1.95, ev=0.077))
    assert "VALUE BET +7.7%" in txt and "Más de 2.5" in txt and "Retabet paga 2.10" in txt


def test_formato_surebet():
    a = Quote("retabet", "1", "A", "B", T, "ganador", "1", 2.1)
    b = Quote("kirolbet", "2", "A", "B", T, "ganador", "2", 2.1)
    txt = format_surebet(SureBet([a, b], profit=0.05, stakes=[50.0, 50.0]))
    assert "SUREBET +5.00%" in txt and "en Kirolbet: 50.00 €" in txt
