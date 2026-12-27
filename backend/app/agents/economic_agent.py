from __future__ import annotations

from datetime import datetime, timezone
import time
import uuid

from app.agents.state import InvestigationState
from app.providers.economic_provider import get_economic_indicators


def economic_intelligence_agent(state: InvestigationState) -> dict:
    t0 = time.perf_counter()
    sym = state["symbol"]
    sector = state["sector"]
    indicators = get_economic_indicators(symbol=sym)

    new_evidence = []
    for ind in indicators[:3]:
        new_evidence.append(
            {
                "id": f"ev-econ-{uuid.uuid4().hex[:8]}",
                "agent_name": "Agent 3: Economic Intelligence Agent",
                "category": "economic",
                "claim_type": "verified_fact",
                "summary": f"{ind.name}: {ind.value} (prev {ind.previous_value}). {ind.impact_summary}",
                "source_name": ind.source,
                "source_url": ind.source_url,
                "timestamp": ind.as_of,
                "credibility": "high",
                "supports_explanation": f"Macro backdrop relevant to {sector}.",
            }
        )

    summary = f"Evaluated {len(indicators)} RBI/MoSPI macroeconomic indicator(s) relevant to {sector}."
    dur = max(1, int((time.perf_counter() - t0) * 1000))
    trace = {
        "agent_name": "Agent 3: Economic Intelligence Agent",
        "role": "RBI Policy, Inflation, FX & Macro Spillover",
        "status": "completed",
        "duration_ms": dur,
        "summary": summary,
        "key_findings": [f"{i.name}: {i.value} — {i.change_note}" for i in indicators[:3]],
        "evidence_count": len(new_evidence),
    }

    return {
        "economic_findings": {
            "summary": summary,
            "indicators": [i.model_dump() for i in indicators],
        },
        "evidence_items": [*(state.get("evidence_items") or []), *new_evidence],
        "agent_traces": [*(state.get("agent_traces") or []), trace],
    }
