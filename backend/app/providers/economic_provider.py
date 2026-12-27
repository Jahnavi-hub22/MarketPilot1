from __future__ import annotations

from typing import Optional

from app.data.historical_scenarios import INDIAN_STOCK_UNIVERSE
from app.data.knowledge_base import ECONOMIC_INDICATORS
from app.models.schemas import EconomicIndicator


def get_economic_indicators(symbol: Optional[str] = None) -> list[EconomicIndicator]:
    indicators = [EconomicIndicator(**item) for item in ECONOMIC_INDICATORS]
    if not symbol:
        return indicators
    sym = symbol.upper()
    sector = INDIAN_STOCK_UNIVERSE.get(sym, {}).get("sector")
    if not sector:
        return indicators
    relevant = [ind for ind in indicators if sector in ind.affected_sectors]
    return relevant if relevant else indicators
