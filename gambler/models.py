"""Estructuras de datos comunes a todas las casas de apuestas."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Quote:
    """Una cuota concreta: una selección de un mercado de un partido en una casa.

    Mercados normalizados:
      - "1x2"          selecciones "1", "X", "2"
      - "doble_oport"  selecciones "1X", "X2", "12"
      - "totales"      selecciones "over"/"under", con la línea en `line` (p. ej. 2.5)
      - "ganador"      selecciones "1", "2" (deportes sin empate)
    """

    bookmaker: str
    event_id: str
    home: str
    away: str
    start: datetime | None  # hora de inicio en Europe/Madrid (None si no se sabe)
    market: str
    selection: str
    odds: float
    line: float | None = None
    url: str | None = None
