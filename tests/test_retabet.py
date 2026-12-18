from datetime import date
from pathlib import Path

from gambler.retabet import parse_league_html

FIXTURE = Path(__file__).parent / "fixtures" / "retabet_serie_a.html"
TODAY = date(2026, 12, 18)


def _quotes():
    return parse_league_html(FIXTURE.read_text(encoding="utf-8"), today=TODAY)


def test_partidos_y_equipos():
    q = _quotes()
    partidos = {(x.home, x.away) for x in q}
    assert partidos == {("Frosinone", "Lazio"), ("Milán", "Como"), ("Inter de Milán", "Sassuolo")}


def test_1x2():
    q = [x for x in _quotes() if x.home == "Frosinone" and x.market == "1x2"]
    assert {x.selection: x.odds for x in q} == {"1": 3.21, "X": 3.97, "2": 2.10}


def test_totales_y_doble_oportunidad():
    q = [x for x in _quotes() if x.home == "Frosinone"]
    tot = {x.selection: (x.line, x.odds) for x in q if x.market == "totales"}
    assert tot == {"over": (3.5, 1.96), "under": (3.5, 1.86)}
    dc = {x.selection: x.odds for x in q if x.market == "doble_oport"}
    assert dc == {"1X": 1.74, "X2": 1.36, "12": 1.28}


def test_fechas():
    starts = {x.home: x.start for x in _quotes()}
    assert starts["Frosinone"].isoformat() == "2026-12-18T18:30:00+01:00"
    assert starts["Milán"].isoformat() == "2026-12-19T18:00:00+01:00"
    # 03/01 visto en diciembre -> enero del año siguiente
    assert starts["Inter de Milán"].isoformat() == "2027-01-03T12:30:00+01:00"


def test_cuota_con_dos_digitos():
    q = [x for x in _quotes() if x.home == "Inter de Milán" and x.selection == "2"]
    assert q[0].odds == 10.45
