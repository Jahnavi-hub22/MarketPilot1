from __future__ import annotations

from datetime import datetime, timezone
import json
import time
from typing import Any, Optional
import uuid

from langgraph.graph import END, START, StateGraph

from app.agents.anomaly_agent import anomaly_detection_agent
from app.agents.business_agent import business_intelligence_agent
from app.agents.cyber_agent import cybersecurity_intelligence_agent
from app.agents.economic_agent import economic_intelligence_agent
from app.agents.llm_client import generate_text_with_llm, try_parse_json_block
from app.agents.market_agent import market_intelligence_agent
from app.agents.news_agent import news_intelligence_agent
from app.agents.state import InvestigationState
from app.data.historical_scenarios import DEMO_SCENARIOS, INDIAN_STOCK_UNIVERSE
from app.db import get_db
from app.models.schemas import AnomalyAlert, InvestigationRecord, InvestigationReport
from app.providers.market_provider import get_stock_ohlcv


def chief_orchestrator_node(state: InvestigationState) -> dict:
    """
    Agent 7: Chief Intelligence / Orchestrator Agent.
    - Checks evidence quality & separates verified facts from unverified rumours / AI hypotheses
    - Detects conflicting signals across agents
    - Synthesizes final structured InvestigationReport (via configured LLM or deterministic fallback)
    """
    t0 = time.perf_counter()
    sym = state["symbol"]
    company = state["company_name"]
    sector = state["sector"]
    am = state["anomaly_metrics"]
    mkt = state["market_findings"]
    news = state["news_findings"]
    econ = state["economic_findings"]
    cyber = state["cyber_findings"]
    biz = state["business_findings"]
    evidence = state.get("evidence_items", [])
    scenario_id = state.get("scenario_id")

    verified_facts = [
        f"Statistical observation: {sym} closed at ₹{am['latest_close']:,.2f} ({am['price_change_pct']:+.2f}% vs previous close ₹{am['previous_close']:,.2f}) "
        f"with volume {am['latest_volume']:,} ({am['volume_ratio']:.2f}x 20-day mean, Volume Z={am['volume_z_score']:+.2f}σ).",
        f"Historical baseline: {mkt['historical_behaviour']}",
    ]
    for ev in evidence:
        if ev["claim_type"] == "verified_fact" and ev["credibility"] in ("high", "medium"):
            if ev["category"] in ("news", "cybersecurity", "economic"):
                verified_facts.append(f"[{ev['source_name']}] {ev['summary']}")

    # Deduplicate while preserving order
    verified_facts = list(dict.fromkeys(verified_facts))[:7]

    # Conflict & Evidence Quality Checks
    conflicts: list[str] = []
    if news.get("unverified_count", 0) > 0:
        conflicts.append(
            f"Source conflict flagged: {news['unverified_count']} unverified social-media rumour item(s) detected; "
            "excluded from verified facts until corroborated by NSE/BSE or regulator filings."
        )
    if news.get("avg_sentiment", 0.0) > 0.1 and am["price_change_pct"] < -2.0:
        conflicts.append(
            "Signal divergence: Headline sentiment is mildly positive/neutral while price dropped sharply, "
            "suggesting institutional rebalancing, profit-booking, or uncaptured derivatives positioning."
        )
    elif news.get("avg_sentiment", 0.0) < -0.2 and am["price_change_pct"] > 2.0:
        conflicts.append(
            "Signal divergence: Cautious/negative headlines contrast with positive price momentum; "
            "market may be pricing in forward recovery or broader sector inflows."
        )
    if not cyber.get("direct_company_breach") and am["volume_ratio"] >= 2.5:
        conflicts.append(
            "Cyber attribution check: No confirmed corporate data breach found for this ticker; "
            "abnormal market activity should not be attributed to cyber disruption without official disclosure."
        )
    if not conflicts:
        conflicts.append("No major inter-agent source contradictions observed, though intraday order-book/F&O block data is not included.")

    # Alternative explanations (Correlation != Causation)
    alternatives = [
        "Institutional block rebalancing, index-weight adjustment, or F&O expiry positioning (not visible in daily cash OHLCV alone).",
        f"Sector-wide capital rotation across {sector} peers rather than purely company-specific news.",
        "Algorithmic momentum/mean-reversion triggers amplifying intraday turnover once key price levels broke.",
    ]

    # AI Hypotheses (explicitly marked as non-fact hypotheses)
    ai_hypotheses = []
    if scenario_id and scenario_id in DEMO_SCENARIOS:
        for ctx in DEMO_SCENARIOS[scenario_id]["documented_context"]:
            ai_hypotheses.append(f"Contextual hypothesis (historical pattern): {ctx}")
    else:
        if am["price_change_pct"] < -2.0 and news.get("credible_count", 0) > 0:
            ai_hypotheses.append(
                f"Hypothesis: Elevated turnover and downward repricing in {sym} may reflect market digestion of recent earnings/margin or macro liquidity developments."
            )
        elif am["price_change_pct"] > 2.0:
            ai_hypotheses.append(
                f"Hypothesis: Volume-backed upward move in {sym} may reflect accumulation or positive sector sentiment, though causation cannot be confirmed solely from co-occurring news."
            )
        else:
            ai_hypotheses.append(
                f"Hypothesis: Elevated turnover without extreme directional price break may indicate two-way institutional accumulation/distribution."
            )

    if cyber.get("direct_company_breach"):
        ai_hypotheses.append(
            f"Hypothesis: Publicly disclosed subsidiary cyber event may have contributed to heightened risk-off volume while investors assess SLA/remediation scope."
        )

    uncertainties = [
        "Co-occurrence of news, macro updates, or cyber advisories around the same session does NOT prove direct causation of the stock move.",
        "Daily OHLCV datasets do not distinguish institutional FII/DII block trades, delivery percentage, or options open-interest shifts.",
        "Unverified social-media narratives may lag or distort actual institutional drivers.",
    ]

    relevant_devs = []
    for h in news.get("headlines", [])[:3]:
        relevant_devs.append(f"News ({h['credibility_tier']}): {h['title']}")
    for ind in econ.get("indicators", [])[:2]:
        relevant_devs.append(f"Macro ({ind['source']}): {ind['name']} at {ind['value']} — {ind['change_note']}")
    for inc in cyber.get("incidents", [])[:2]:
        relevant_devs.append(f"Cyber ({inc['verification_status']}): {inc['title']}")

    affected = [
        f"{company} ({sym}) — Primary investigated entity",
        f"Sector Peer Group: {sector}",
    ]
    if mkt.get("peer_comparison"):
        affected.append(mkt["peer_comparison"])

    what_happened = (
        f"{company} ({sym}) recorded a {am['price_change_pct']:+.2f}% move to ₹{am['latest_close']:,.2f} on trading volume of "
        f"{am['latest_volume']:,} shares ({am['volume_ratio']:.2f}x its 20-day rolling average of {int(am['rolling_mean_volume_20d']):,})."
    )
    why_flagged = am["why_flagged"]

    beginner_summary = (
        f"In plain terms: {company} ({sym}) saw much higher trading activity than usual ({am['volume_ratio']:.1f}x normal volume) "
        f"with a {am['price_change_pct']:+.2f}% price change. MarketPilot checked financial news, RBI economic indicators, "
        f"company risks, and public cybersecurity advisories. While several relevant developments were found, MarketPilot "
        f"separates confirmed facts from possible explanations so you can see both the evidence and what remains uncertain."
    )

    # Attempt optional LLM synthesis to enrich narrative prose using ONLY verified context
    llm_mode = "deterministic_fallback"
    llm_prompt = (
        f"You are MarketPilot Chief Intelligence Orchestrator. Produce a JSON object with keys "
        f"'what_happened', 'beginner_summary', and 'ai_hypotheses' (array of 2-3 cautious non-causal hypotheses) "
        f"for {company} ({sym}) in {sector}. Strictly rely ONLY on these facts and never invent prices or claim causation:\n"
        f"Metrics: {json.dumps(am)}\nVerified facts: {json.dumps(verified_facts)}\nConflicts: {json.dumps(conflicts)}"
    )
    llm_raw, llm_mode = generate_text_with_llm(
        llm_prompt,
        system_instruction="Be strictly factual, distinguish facts from hypotheses, never give buy/sell advice, output valid JSON only.",
    )
    if llm_raw:
        parsed = try_parse_json_block(llm_raw)
        if parsed:
            if isinstance(parsed.get("what_happened"), str) and len(parsed["what_happened"]) > 20:
                what_happened = parsed["what_happened"]
            if isinstance(parsed.get("beginner_summary"), str) and len(parsed["beginner_summary"]) > 20:
                beginner_summary = parsed["beginner_summary"]
            if isinstance(parsed.get("ai_hypotheses"), list) and parsed["ai_hypotheses"]:
                ai_hypotheses = [str(x) for x in parsed["ai_hypotheses"][:4]]

    # Confidence heuristic based on evidence count and absence of major conflict
    credible_evidence_cnt = sum(1 for e in evidence if e.get("credibility") in ("high", "medium"))
    if credible_evidence_cnt >= 6 and am.get("is_anomaly"):
        confidence = "high" if news.get("credible_count", 0) >= 2 else "moderate"
    elif credible_evidence_cnt >= 4:
        confidence = "moderate"
    else:
        confidence = "low"

    report = InvestigationReport(
        what_happened=what_happened,
        why_flagged=why_flagged,
        historical_behaviour=mkt["historical_behaviour"],
        relevant_developments=relevant_devs,
        verified_facts=verified_facts,
        ai_hypotheses=ai_hypotheses,
        supporting_evidence=evidence,
        alternative_explanations=alternatives,
        affected_companies_and_sectors=affected,
        conflicting_or_missing_info=conflicts,
        uncertainties=uncertainties,
        beginner_summary=beginner_summary,
        responsible_ai_disclaimer=(
            "Analytical & Educational Intelligence Only: MarketPilot distinguishes verified observations from AI hypotheses, "
            "does not imply correlation equals causation, and does not provide personalised buy/sell instructions."
        ),
    )

    dur = max(1, int((time.perf_counter() - t0) * 1000))
    trace = {
        "agent_name": "Agent 7: Chief Intelligence / Orchestrator Agent",
        "role": "Evidence Verification, Conflict Check & Final Synthesis",
        "status": "completed",
        "duration_ms": dur,
        "summary": (
            f"Synthesized {len(evidence)} evidence items across 6 specialist agents "
            f"(confidence={confidence}, mode={llm_mode})."
        ),
        "key_findings": [
            f"Verified facts retained: {len(verified_facts)}",
            f"Conflicts / source cautions surfaced: {len(conflicts)}",
            f"Alternative explanations documented: {len(alternatives)}",
        ],
        "evidence_count": len(evidence),
    }

    return {
        "confidence_level": confidence,
        "llm_mode": llm_mode,
        "report": report.model_dump(),
        "agent_traces": [*(state.get("agent_traces") or []), trace],
    }


def _build_investigation_graph():
    graph = StateGraph(InvestigationState)
    graph.add_node("anomaly_agent", anomaly_detection_agent)
    graph.add_node("market_agent", market_intelligence_agent)
    graph.add_node("news_agent", news_intelligence_agent)
    graph.add_node("economic_agent", economic_intelligence_agent)
    graph.add_node("cyber_agent", cybersecurity_intelligence_agent)
    graph.add_node("business_agent", business_intelligence_agent)
    graph.add_node("chief_orchestrator", chief_orchestrator_node)

    graph.add_edge(START, "anomaly_agent")
    graph.add_edge("anomaly_agent", "market_agent")
    graph.add_edge("market_agent", "news_agent")
    graph.add_edge("news_agent", "economic_agent")
    graph.add_edge("economic_agent", "cyber_agent")
    graph.add_edge("cyber_agent", "business_agent")
    graph.add_edge("business_agent", "chief_orchestrator")
    graph.add_edge("chief_orchestrator", END)
    return graph.compile()


_COMPILED_GRAPH = _build_investigation_graph()


def run_investigation(
    symbol: str,
    trigger_type: str = "manual",
    alert: Optional[AnomalyAlert] = None,
    scenario_id: Optional[str] = None,
    user_id: Optional[str] = None,
) -> InvestigationRecord:
    sym = symbol.upper().strip()
    if sym not in INDIAN_STOCK_UNIVERSE:
        raise KeyError(f"Unsupported symbol: {sym}")

    meta = INDIAN_STOCK_UNIVERSE[sym]
    ohlcv_rows, prov = get_stock_ohlcv(sym, days=60, scenario_id=scenario_id)

    initial_state: InvestigationState = {
        "symbol": sym,
        "company_name": meta["company_name"],
        "sector": meta["sector"],
        "trigger_type": trigger_type,
        "scenario_id": scenario_id,
        "alert": alert.model_dump() if alert else None,
        "ohlcv_rows": ohlcv_rows,
        "data_mode": prov.data_mode,
        "data_source": prov.data_source,
        "evidence_items": [],
        "agent_traces": [],
    }

    final_state = _COMPILED_GRAPH.invoke(initial_state)

    record = InvestigationRecord(
        id=str(uuid.uuid4()),
        alert_id=alert.id if alert else None,
        symbol=sym,
        company_name=meta["company_name"],
        sector=meta["sector"],
        trigger_type=trigger_type,  # type: ignore[arg-type]
        status="completed",
        confidence_level=final_state["confidence_level"],  # type: ignore[arg-type]
        data_mode=prov.data_mode,
        llm_mode=final_state["llm_mode"],
        report=InvestigationReport(**final_state["report"]),
        agent_traces=final_state["agent_traces"],
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    get_db().save_investigation(record.model_dump(), user_id=user_id)
    return record
