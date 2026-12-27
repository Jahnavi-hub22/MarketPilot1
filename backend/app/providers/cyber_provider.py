from __future__ import annotations

from typing import Optional

from app.data.historical_scenarios import INDIAN_STOCK_UNIVERSE
from app.data.knowledge_base import CYBER_INCIDENTS
from app.models.schemas import CyberIncident


def get_cyber_incidents(
    symbol: Optional[str] = None,
    category: Optional[str] = None,
) -> list[CyberIncident]:
    incidents = [CyberIncident(**item) for item in CYBER_INCIDENTS]
    if symbol:
        sym = symbol.upper()
        sector = INDIAN_STOCK_UNIVERSE.get(sym, {}).get("sector", "")
        matched = [
            inc
            for inc in incidents
            if sym in inc.related_symbols or (sector and inc.sector == sector)
        ]
        # Always include the anti-misinformation / source-credibility reference when investigating
        incidents = matched if matched else [inc for inc in incidents if inc.category == "source_warning"]
    if category and category != "all":
        incidents = [inc for inc in incidents if inc.category == category]
    return incidents
