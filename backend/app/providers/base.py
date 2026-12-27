from __future__ import annotations

from datetime import datetime, timezone
from app.models.schemas import DataMode, ProvenanceMeta


def make_provenance(data_mode: DataMode, data_source: str) -> ProvenanceMeta:
    disclaimers = {
        "live_delayed": (
            "Delayed market data retrieved from public exchange feed (typically ~15 min delay). "
            "For educational & analytical intelligence only — not investment advice."
        ),
        "historical_replay": (
            "HISTORICAL REPLAY / DEMO MODE: Reconstructed baseline & documented historical Indian market scenario "
            "for demonstration when live feed is disabled or unavailable. Not live NSE/BSE prices."
        ),
        "simulated_demo": (
            "SIMULATED DEMO DATA: Clearly labelled synthetic/historical replay dataset for educational testing. "
            "Not live NSE/BSE prices."
        ),
    }
    return ProvenanceMeta(
        data_mode=data_mode,
        data_source=data_source,
        retrieved_at=datetime.now(timezone.utc).isoformat(),
        is_live=(data_mode == "live_delayed"),
        disclaimer=disclaimers[data_mode],
    )
