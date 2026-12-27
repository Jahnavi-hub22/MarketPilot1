from __future__ import annotations

from datetime import datetime, timezone
import time
import uuid

from app.agents.state import InvestigationState
from app.providers.cyber_provider import get_cyber_incidents


def cybersecurity_intelligence_agent(state: InvestigationState) -> dict:
    t0 = time.perf_counter()
    sym = state["symbol"]
    incidents = get_cyber_incidents(symbol=sym)

    confirmed = [i for i in incidents if i.verification_status in ("confirmed_public_disclosure", "official_advisory")]
    unverified = [i for i in incidents if i.verification_status == "unverified_report"]

    new_evidence = []
    for inc in incidents[:3]:
        is_unv = inc.verification_status == "unverified_report"
        new_evidence.append(
            {
                "id": f"ev-cyber-{uuid.uuid4().hex[:8]}",
                "agent_name": "Agent 4: Cybersecurity Intelligence Agent",
                "category": "cybersecurity",
                "claim_type": "hypothesis" if is_unv else "verified_fact",
                "summary": f"[{inc.verification_status.upper()}] {inc.title}. Business impact: {inc.business_impact_analysis}",
                "source_name": inc.source_name,
                "source_url": inc.source_url,
                "timestamp": inc.published_at,
                "credibility": "unverified" if is_unv else "high",
                "supports_explanation": inc.credibility_notes,
            }
        )

    direct_company_breach = any(sym in i.related_symbols and i.category == "corporate_breach" for i in confirmed)
    summary = (
        f"Reviewed {len(incidents)} cyber advisories/disclosures ({len(confirmed)} confirmed/official, {len(unverified)} unverified). "
        + (
            f"Confirmed public corporate cyber disclosure found linked to {sym}."
            if direct_company_breach
            else f"No confirmed direct corporate breach found for {sym}; sector phishing/scam advisories noted."
        )
    )
    dur = max(1, int((time.perf_counter() - t0) * 1000))
    trace = {
        "agent_name": "Agent 4: Cybersecurity Intelligence Agent",
        "role": "Public Cyber Incidents, Phishing/Scam Advisories & Source Credibility",
        "status": "completed",
        "duration_ms": dur,
        "summary": summary,
        "key_findings": [f"[{i.verification_status}] {i.title}" for i in incidents[:3]],
        "evidence_count": len(new_evidence),
    }

    return {
        "cyber_findings": {
            "summary": summary,
            "direct_company_breach": direct_company_breach,
            "incidents": [i.model_dump() for i in incidents],
        },
        "evidence_items": [*(state.get("evidence_items") or []), *new_evidence],
        "agent_traces": [*(state.get("agent_traces") or []), trace],
    }
