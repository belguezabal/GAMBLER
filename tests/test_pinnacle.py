from gambler.pinnacle import parse

SAMPLE = [
    {
        "id": "abc",
        "sport_key": "soccer_italy_serie_a",
        "commence_time": "2026-12-18T17:30:00Z",
        "home_team": "Frosinone",
        "away_team": "Lazio",
        "bookmakers": [
            {
                "key": "pinnacle",
                "markets": [
                    {
                        "key": "h2h",
                        "outcomes": [
                            {"name": "Frosinone", "price": 3.30},
                            {"name": "Lazio", "price": 2.20},
                            {"name": "Draw", "price": 3.60},
                        ],
                    },
                    {
                        "key": "totals",
                        "outcomes": [
                            {"name": "Over", "price": 2.05, "point": 3.5},
                            {"name": "Under", "price": 1.80, "point": 3.5},
                        ],
                    },
                ],
            }
        ],
    }
]


def test_parse():
    q = parse(SAMPLE)
    h2h = {x.selection: x.odds for x in q if x.market == "1x2"}
    assert h2h == {"1": 3.30, "2": 2.20, "X": 3.60}
    tot = {x.selection: (x.line, x.odds) for x in q if x.market == "totales"}
    assert tot == {"over": (3.5, 2.05), "under": (3.5, 1.80)}
    assert q[0].start.isoformat() == "2026-12-18T18:30:00+01:00"
