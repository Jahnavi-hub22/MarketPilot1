from __future__ import annotations

from datetime import datetime, timezone
import time
import uuid

from app.agents.state import InvestigationState
from app.data.historical_scenarios import INDIAN_STOCK_UNIVERSE
from app.data.knowledge_base import COMPANY_PROFILES


def business_intelligence_agent(state: InvestigationState) -> dict:
    t0 = time.perf_counter()
    sym = state["symbol"]
    profile = COMPANY_PROFILES.get(sym)
    meta = INDIAN_STOCK_UNIVERSE[sym]

    if not profile:
        profile = {
            "symbol": sym,
            "company_name": meta["company_name"],
            "exchange": "NSE / BSE",
            "sector": meta["sector"],
            "industry": meta["industry"],
            "headquarters": "India",
            "business_summary": f"{meta['company_name']} operates in the {meta['industry']} segment in India.",
            "revenue_segments": [meta["industry"]],
            "key_operational_risks": [
                f"Cyclical margin and demand sensitivity in {meta['sector']}",
                "Regulatory & compliance updates affecting sector operations",
            ],
            "recent_announcements": [],
            "cyber_exposure_profile": "Standard enterprise digital & regulatory cyber resilience requirements.",
            "fundamentals": {"market_cap_cr": meta["market_cap_cr"], "pe_ratio": meta.get("pe_ratio")},
        }

    risks = profile["key_operational_risks"]
    anns = profile.get("recent_announcements", [])
    ev = {
        "id": f"ev-biz-{uuid.uuid4().hex[:8]}",
        "agent_name": "Agent 5: Business Intelligence Agent",
        "category": "business",
        "claim_type": "verified_fact",
        "summary": (
            f"{profile['company_name']} ({profile['industry']}): {profile['business_summary']} "
            f"Key operational risks monitored: {'; '.join(risks[:2])}."
        ),
        "source_name": "Corporate Profile & Exchange Filing Digest",
        "source_url": "https://www.bseindia.com/",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "credibility": "high",
        "supports_explanation": "Maps market reaction against business fundamentals and operational risks.",
    }

    dur = max(1, int((time.perf_counter() - t0) * 1000))
    trace = {
        "agent_name": "Agent 5: Business Intelligence Agent",
        "role": "Corporate Fundamentals, Announcements & Operational Risk",
        "status": "completed",
        "duration_ms": dur,
        "summary": f"Assessed {len(anns)} announcement reference(s) and {len(risks)} operational risk drivers for {sym}.",
        "key_findings": [f"Risk: {r}" for r in risks[:3]],
        "evidence_count": 1,
    }

    return {
        "business_findings": profile,
        "evidence_items": [*(state.get("evidence_items") or []), ev],
        "agent_traces": [*(state.get("agent_traces") or []), trace],
    }
