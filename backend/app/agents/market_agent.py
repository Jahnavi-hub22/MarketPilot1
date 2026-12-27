from __future__ import annotations

from datetime import datetime, timezone
import time
import uuid

import numpy as np
import pandas as pd

from app.agents.state import InvestigationState
from app.data.historical_scenarios import INDIAN_STOCK_UNIVERSE
from app.providers.market_provider import build_stock_snapshot


def market_intelligence_agent(state: InvestigationState) -> dict:
    t0 = time.perf_counter()
    sym = state["symbol"]
    sector = state["sector"]
    scenario_id = state.get("scenario_id")
    df = pd.DataFrame(state["ohlcv_rows"])
    df["return_pct"] = df["close"].pct_change() * 100.0

    # Historical behaviour summary over 20d and full 60d window
    ret_20 = ((df["close"].iloc[-2] / df["close"].iloc[-21]) - 1.0) * 100.0 if len(df) >= 22 else 0.0
    avg_abs_move = float(df["return_pct"].iloc[:-1].abs().mean()) if len(df) > 2 else 1.0
    max_prev_vol = int(df["volume"].iloc[:-1].max()) if len(df) > 2 else int(df["volume"].iloc[-1])
    latest_vol = int(df["volume"].iloc[-1])
    meta = INDIAN_STOCK_UNIVERSE[sym]
    latest_close = float(df["close"].iloc[-1])
    pct_from_52h = ((latest_close / meta["week_52_high"]) - 1.0) * 100.0

    # Peer sector comparison
    peers = [s for s, m in INDIAN_STOCK_UNIVERSE.items() if m["sector"] == sector and s != sym]
    peer_moves = []
    for p in peers[:4]:
        snap = build_stock_snapshot(p, scenario_id=scenario_id)
        peer_moves.append(f"{p} ({snap.change_percent:+.2f}%, {snap.volume_ratio:.1f}x vol)")

    hist_summary = (
        f"Prior to the latest session, {sym} returned {ret_20:+.2f}% over the trailing 20 sessions with an average "
        f"absolute daily move of {avg_abs_move:.2f}%. Latest volume ({latest_vol:,}) compares to a prior 59-day peak of "
        f"{max_prev_vol:,}. Stock trades {pct_from_52h:+.1f}% from its 52-week high (₹{meta['week_52_high']:,.2f})."
    )
    peer_summary = (
        f"Sector peers in {sector}: " + (", ".join(peer_moves) if peer_moves else "No direct peer tickers in baseline universe.")
    )

    ev = {
        "id": f"ev-mkt-{uuid.uuid4().hex[:8]}",
        "agent_name": "Agent 1: Market Intelligence Agent",
        "category": "market",
        "claim_type": "verified_fact",
        "summary": f"{hist_summary} {peer_summary}",
        "source_name": state.get("data_source", "NSE/BSE OHLCV Dataset"),
        "source_url": "https://www.nseindia.com/",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "credibility": "high",
        "supports_explanation": "Establishes whether move is idiosyncratic to the company or sector-wide.",
    }

    dur = max(1, int((time.perf_counter() - t0) * 1000))
    trace = {
        "agent_name": "Agent 1: Market Intelligence Agent",
        "role": "Price, Volume, Historical Baseline & Sector Peer Comparison",
        "status": "completed",
        "duration_ms": dur,
        "summary": hist_summary,
        "key_findings": [
            f"Trailing 20-day pre-event trend: {ret_20:+.2f}%",
            f"Historical typical daily move: ±{avg_abs_move:.2f}%",
            f"Distance from 52W High: {pct_from_52h:+.1f}%",
            peer_summary,
        ],
        "evidence_count": 1,
    }

    return {
        "market_findings": {
            "historical_behaviour": hist_summary,
            "peer_comparison": peer_summary,
            "trailing_20d_return_pct": round(float(ret_20), 2),
            "avg_abs_daily_move_pct": round(avg_abs_move, 2),
            "pct_from_52w_high": round(float(pct_from_52h), 2),
        },
        "evidence_items": [*(state.get("evidence_items") or []), ev],
        "agent_traces": [*(state.get("agent_traces") or []), trace],
    }
