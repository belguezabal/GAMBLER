from datetime import datetime
from zoneinfo import ZoneInfo

from gambler.detector import fair_probabilities, find_surebets, find_value_bets, same_team
from gambler.models import Quote

T = datetime(2026, 12, 18, 18, 30, tzinfo=ZoneInfo("Europe/Madrid"))


def q(bm, home, away, market, sel, odds, line=None, ev="e"):
    return Quote(bm, f"{bm}-{ev}", home, away, T, market, sel, odds, line)


def test_mismo_equipo_con_nombres_distintos():
    assert same_team("Inter de Milán", "Inter Milan")
    assert same_team("Milán", "AC Milan")
    assert same_team("Frosinone", "Frosinone Calcio")
    assert not same_team("Lazio", "Roma")


def test_quitar_margen():
    probs = fair_probabilities([q("p", "A", "B", "ganador", "1", 1.95), q("p", "A", "B", "ganador", "2", 1.95)])
    assert abs(probs["1"] - 0.5) < 1e-9


def test_value_bet():
    pinnacle = [
        q("pinnacle", "Frosinone Calcio", "Lazio", "1x2", "1", 3.30),
        q("pinnacle", "Frosinone Calcio", "Lazio", "1x2", "X", 3.60),
        q("pinnacle", "Frosinone Calcio", "Lazio", "1x2", "2", 2.20),
    ]
    retabet = [
        q("retabet", "Frosinone", "Lazio", "1x2", "1", 3.60),  # paga de más
        q("retabet", "Frosinone", "Lazio", "1x2", "X", 3.40),
        q("retabet", "Frosinone", "Lazio", "1x2", "2", 2.10),
    ]
    vbs = find_value_bets(retabet, pinnacle, min_ev=0.03)
    assert [v.quote.selection for v in vbs] == ["1"]
    assert vbs[0].ev > 0.05


def test_surebet():
    quotes = [
        q("retabet", "A", "B", "totales", "over", 2.15, 2.5),
        q("retabet", "A", "B", "totales", "under", 1.70, 2.5),
        q("kirolbet", "A", "B", "totales", "over", 1.80, 2.5),
        q("kirolbet", "A", "B", "totales", "under", 2.05, 2.5),
    ]
    sb = find_surebets(quotes)
    assert len(sb) == 1
    assert {l.bookmaker for l in sb[0].legs} == {"retabet", "kirolbet"}
    assert sb[0].profit > 0.03
    assert abs(sum(sb[0].stakes) - 100) < 0.05


def test_sin_surebet_en_una_sola_casa():
    quotes = [q("retabet", "A", "B", "ganador", "1", 2.1), q("retabet", "A", "B", "ganador", "2", 2.1)]
    assert find_surebets(quotes) == []
