"""Detector de value bets y surebets.

Value bet: una casa paga una cuota mayor que la "justa".
  - Cuota justa = 1 / probabilidad real.
  - La probabilidad real se estima con Pinnacle quitándole su margen
    (método proporcional: se reparten las probabilidades para que sumen 1).
  - Valor esperado (EV) = cuota_casa * prob_real - 1.  Si EV > umbral, alerta.

Surebet: escogiendo la mejor cuota de cada resultado entre varias casas,
  sum(1/cuota) < 1. El beneficio garantizado es 1/sum(1/cuota) - 1.
"""

import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from difflib import SequenceMatcher

from .models import Quote

# Selecciones que forman un mercado completo (para quitar el margen / surebets).
OUTCOMES = {
    "1x2": ("1", "X", "2"),
    "ganador": ("1", "2"),
    "totales": ("over", "under"),
}

_STOPWORDS = {"fc", "cf", "cd", "ud", "sd", "ac", "as", "ss", "us", "de", "club", "calcio", "afc", "sc"}
# Nombres que cambian mucho entre casas. Se amplía cuando haga falta.
_ALIASES = {
    "milan": "ac milan",
    "inter de milan": "inter milan",
    "bolonia": "bologna",
    "napoles": "napoli",
    "atletico de madrid": "atletico madrid",
}


def _norm(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().strip()
    s = _ALIASES.get(s, s)
    return " ".join(w for w in s.replace("-", " ").replace(".", " ").split() if w not in _STOPWORDS)


def same_team(a: str, b: str) -> bool:
    na, nb = _norm(a), _norm(b)
    if not na or not nb:
        return False
    return na == nb or na in nb or nb in na or SequenceMatcher(None, na, nb).ratio() >= 0.8


def same_event(a: Quote, b: Quote, tolerance_min: int = 20) -> bool:
    if a.start and b.start and abs(a.start - b.start) > timedelta(minutes=tolerance_min):
        return False
    return same_team(a.home, b.home) and same_team(a.away, b.away)


def fair_probabilities(quotes: list[Quote]) -> dict[str, float] | None:
    """Probabilidades sin margen de un mercado completo de una casa."""
    if not quotes:
        return None
    outcomes = OUTCOMES.get(quotes[0].market)
    by_sel = {q.selection: q.odds for q in quotes}
    if not outcomes or set(by_sel) != set(outcomes):
        return None
    implied = {s: 1 / o for s, o in by_sel.items()}
    total = sum(implied.values())  # > 1 por el margen de la casa
    return {s: p / total for s, p in implied.items()}


def _market_key(q: Quote) -> tuple:
    return (q.market, q.line)


def _group_by_event(quotes: list[Quote]) -> dict[tuple, list[Quote]]:
    groups: dict[tuple, list[Quote]] = defaultdict(list)
    for q in quotes:
        groups[(q.bookmaker, q.event_id)].append(q)
    return groups


@dataclass
class ValueBet:
    quote: Quote
    fair_odds: float
    ev: float  # 0.05 = +5 %


def find_value_bets(soft: list[Quote], sharp: list[Quote], min_ev: float = 0.03) -> list[ValueBet]:
    """Compara las cuotas de las casas "blandas" (Retabet, Kirolbet) con Pinnacle."""
    sharp_events = _group_by_event(sharp)
    results: list[ValueBet] = []
    for (_, _), soft_qs in _group_by_event(soft).items():
        ref = soft_qs[0]
        match = next((qs for qs in sharp_events.values() if same_event(ref, qs[0])), None)
        if not match:
            continue
        sharp_markets: dict[tuple, list[Quote]] = defaultdict(list)
        for q in match:
            sharp_markets[_market_key(q)].append(q)
        for q in soft_qs:
            probs = fair_probabilities(sharp_markets.get(_market_key(q), []))
            if not probs or q.selection not in probs:
                continue
            p = probs[q.selection]
            ev = q.odds * p - 1
            if ev >= min_ev:
                results.append(ValueBet(quote=q, fair_odds=round(1 / p, 3), ev=round(ev, 4)))
    return sorted(results, key=lambda v: v.ev, reverse=True)


@dataclass
class SureBet:
    legs: list[Quote]  # la mejor cuota de cada resultado
    profit: float  # 0.02 = +2 % garantizado
    stakes: list[float]  # reparto para apostar 100 € en total


def find_surebets(quotes: list[Quote], min_profit: float = 0.0) -> list[SureBet]:
    """Busca surebets entre casas distintas para el mismo partido y mercado."""
    events = list(_group_by_event(quotes).values())
    # Agrupa eventos equivalentes de distintas casas.
    clusters: list[list[Quote]] = []
    for qs in events:
        for cl in clusters:
            if same_event(qs[0], cl[0]):
                cl.extend(qs)
                break
        else:
            clusters.append(list(qs))

    results: list[SureBet] = []
    for cl in clusters:
        by_market: dict[tuple, list[Quote]] = defaultdict(list)
        for q in cl:
            by_market[_market_key(q)].append(q)
        for (market, _), qs in by_market.items():
            outcomes = OUTCOMES.get(market)
            if not outcomes:
                continue
            best = {}
            for q in qs:
                if q.selection in outcomes and (q.selection not in best or q.odds > best[q.selection].odds):
                    best[q.selection] = q
            if set(best) != set(outcomes) or len({q.bookmaker for q in best.values()}) < 2:
                continue
            inv = sum(1 / q.odds for q in best.values())
            profit = 1 / inv - 1
            if profit > min_profit:
                legs = [best[s] for s in outcomes]
                stakes = [round(100 * (1 / q.odds) / inv, 2) for q in legs]
                results.append(SureBet(legs=legs, profit=round(profit, 4), stakes=stakes))
    return sorted(results, key=lambda s: s.profit, reverse=True)
