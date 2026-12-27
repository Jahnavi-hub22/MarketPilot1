from __future__ import annotations

from datetime import datetime, timezone
import json
from fastapi import APIRouter, Depends

from app.agents.llm_client import generate_text_with_llm
from app.auth import get_current_user_optional
from app.data.historical_scenarios import INDIAN_STOCK_UNIVERSE
from app.db import get_db
from app.models.schemas import AssistantQuery, AssistantResponse, UserProfile
from app.providers.cyber_provider import get_cyber_incidents
from app.providers.economic_provider import get_economic_indicators
from app.providers.market_provider import build_stock_snapshot, get_market_overview
from app.providers.news_provider import get_news_feed

router = APIRouter(prefix="/api/assistant", tags=["Conversational AI Assistant"])


def _extract_symbols_from_text(text: str) -> list[str]:
    upper = text.upper()
    found = []
    for sym, meta in INDIAN_STOCK_UNIVERSE.items():
        first_word = meta["company_name"].split()[0].upper()
        if sym in upper or first_word in upper:
            found.append(sym)
    return list(dict.fromkeys(found))


@router.post("/query", response_model=AssistantResponse)
def query_assistant(
    req: AssistantQuery,
    user: UserProfile = Depends(get_current_user_optional),
):
    db = get_db()
    q_low = req.question.lower()
    mentioned = _extract_symbols_from_text(req.question)
    if req.symbol and req.symbol.upper() in INDIAN_STOCK_UNIVERSE and req.symbol.upper() not in mentioned:
        mentioned.insert(0, req.symbol.upper())

    overview = get_market_overview()
    alerts = db.list_alerts(user_id=user.id, limit=10)
    investigations = db.list_investigations(user_id=user.id, limit=10)
    target_inv = (
        db.get_investigation(req.investigation_id)
        if req.investigation_id
        else (
            next((i for i in investigations if mentioned and i["symbol"] == mentioned[0]), None)
            or (investigations[0] if investigations else None)
        )
    )

    sources_used: list[dict[str, str]] = [
        {"title": "Market Overview (NIFTY 50 & SENSEX)", "source": overview.provenance.data_source}
    ]

    # Build rich grounded context packet
    context_packet: dict = {
        "data_mode": overview.provenance.data_mode,
        "indices": [
            {
                "name": idx.name,
                "price": idx.price,
                "change_pct": idx.change_percent,
            }
            for idx in overview.indices
        ],
        "sectors": [s.model_dump() for s in overview.sectors],
        "recent_alerts": [
            {
                "symbol": a["symbol"],
                "severity": a["severity"],
                "title": a["title"],
                "explanation": a["explanation"],
            }
            for a in alerts[:5]
        ],
    }

    if len(mentioned) >= 1:
        context_packet["stocks"] = [build_stock_snapshot(s).model_dump() for s in mentioned[:2]]
        context_packet["news"] = [n.model_dump() for n in get_news_feed(symbol=mentioned[0])[:4]]
        context_packet["cyber"] = [c.model_dump() for c in get_cyber_incidents(symbol=mentioned[0])[:3]]
        context_packet["economic"] = [e.model_dump() for e in get_economic_indicators(symbol=mentioned[0])[:3]]
        sources_used.append({"title": f"{mentioned[0]} News & Filings", "source": "MarketPilot News Provider"})
        sources_used.append({"title": f"{mentioned[0]} Cyber & Risk Feed", "source": "CERT-In / SEBI / Corporate Disclosures"})
    else:
        context_packet["news"] = [n.model_dump() for n in get_news_feed()[:4]]
        context_packet["cyber"] = [c.model_dump() for c in get_cyber_incidents()[:3]]

    if target_inv:
        context_packet["latest_investigation"] = {
            "id": target_inv["id"],
            "symbol": target_inv["symbol"],
            "confidence": target_inv["confidence_level"],
            "what_happened": target_inv["report"]["what_happened"],
            "why_flagged": target_inv["report"]["why_flagged"],
            "verified_facts": target_inv["report"]["verified_facts"],
            "ai_hypotheses": target_inv["report"]["ai_hypotheses"],
            "beginner_summary": target_inv["report"]["beginner_summary"],
            "uncertainties": target_inv["report"]["uncertainties"],
        }
        sources_used.append(
            {
                "title": f"Investigation Report ({target_inv['symbol']})",
                "source": "MarketPilot 7-Agent Orchestrator",
            }
        )

    # Try grounded LLM first
    style_note = (
        "Explain in clear, beginner-friendly language without jargon."
        if req.beginner_friendly
        else "Provide concise institutional-grade analytical prose."
    )
    prompt = (
        f"Answer the user's question using ONLY the verified MarketPilot platform data below. "
        f"Never invent stock prices, headlines, or guarantees. Never give buy/sell advice. "
        f"Clearly state whether data is historical/demo or delayed live.\n"
        f"Style: {style_note}\n"
        f"User Question: {req.question}\n\n"
        f"Platform Data:\n{json.dumps(context_packet, default=str)[:9500]}"
    )
    llm_answer, llm_mode = generate_text_with_llm(
        prompt,
        system_instruction="You are MarketPilot AI Assistant. Be strictly grounded, accurate, educational, and transparent about uncertainty.",
    )

    if llm_answer:
        answer = llm_answer
    else:
        # Deterministic grounded response covering all key assistant intents
        parts: list[str] = []
        mode_tag = (
            "[HISTORICAL REPLAY / DEMO MODE]"
            if not overview.provenance.is_live
            else "[LIVE/DELAYED EXCHANGE FEED]"
        )

        if "compare" in q_low and len(mentioned) >= 2:
            s1 = build_stock_snapshot(mentioned[0])
            s2 = build_stock_snapshot(mentioned[1])
            parts.append(f"**Company Comparison {mode_tag}: {s1.company_name} ({s1.symbol}) vs {s2.company_name} ({s2.symbol})**")
            parts.append(
                f"- **Price & Move:** {s1.symbol} at ₹{s1.price:,.2f} ({s1.change_percent:+.2f}%) vs "
                f"{s2.symbol} at ₹{s2.price:,.2f} ({s2.change_percent:+.2f}%)."
            )
            parts.append(
                f"- **Volume Activity:** {s1.symbol} is trading at {s1.volume_ratio:.2f}x its 20-day average vs "
                f"{s2.symbol} at {s2.volume_ratio:.2f}x."
            )
            parts.append(
                f"- **Valuation & Volatility:** {s1.symbol} P/E {s1.pe_ratio or 'N/A'}, 20d volatility {s1.volatility_20d_pct:.1f}% vs "
                f"{s2.symbol} P/E {s2.pe_ratio or 'N/A'}, 20d volatility {s2.volatility_20d_pct:.1f}%."
            )
            parts.append(f"- **Sectors:** {s1.sector} vs {s2.sector}.")
        elif ("why" in q_low and "flag" in q_low) or ("explain" in q_low and ("investigation" in q_low or "report" in q_low)):
            if target_inv:
                rep = target_inv["report"]
                parts.append(f"**Investigation Summary for {target_inv['company_name']} ({target_inv['symbol']}) {mode_tag}**")
                if req.beginner_friendly:
                    parts.append(rep["beginner_summary"])
                else:
                    parts.append(rep["what_happened"])
                parts.append(f"\n**Why it was flagged:** {rep['why_flagged']}")
                parts.append("\n**Key Verified Facts:**\n" + "\n".join(f"- {f}" for f in rep["verified_facts"][:4]))
                parts.append("\n**Uncertainties & Cautions:**\n" + "\n".join(f"- {u}" for u in rep["uncertainties"][:2]))
            else:
                parts.append(
                    f"No investigation has been generated yet for your query {mode_tag}. "
                    "Run a Watchtower Scan or trigger a Manual Investigation on the Watchtower / Investigations page to inspect full evidence."
                )
        elif "cyber" in q_low or "breach" in q_low or "phishing" in q_low or "scam" in q_low:
            sym_filter = mentioned[0] if mentioned else None
            incs = get_cyber_incidents(symbol=sym_filter)
            parts.append(f"**Cybersecurity Intelligence Summary {mode_tag}**")
            for inc in incs[:4]:
                parts.append(
                    f"- **[{inc.verification_status.replace('_', ' ').upper()}] {inc.title}** ({inc.source_name}): "
                    f"{inc.summary} *Business impact:* {inc.business_impact_analysis}"
                )
        elif "sector" in q_low and ("unusual" in q_low or "activ" in q_low):
            parts.append(f"**Sector Activity Overview {mode_tag}**")
            unusual_secs = [s for s in overview.sectors if s.unusual_activity_count > 0]
            target_secs = unusual_secs if unusual_secs else overview.sectors[:4]
            for sec in target_secs:
                parts.append(
                    f"- **{sec.sector}:** Avg move {sec.avg_change_pct:+.2f}%, unusual signals={sec.unusual_activity_count}, "
                    f"top mover {sec.top_mover} ({sec.top_mover_change_pct:+.2f}%)."
                )
        elif mentioned:
            sym = mentioned[0]
            snap = build_stock_snapshot(sym)
            news = get_news_feed(symbol=sym)
            parts.append(f"**Latest Intelligence for {snap.company_name} ({sym}) {mode_tag}**")
            parts.append(
                f"- **Market Snapshot:** ₹{snap.price:,.2f} ({snap.change_percent:+.2f}%), Volume {snap.volume:,} "
                f"({snap.volume_ratio:.2f}x 20d avg), 20d Volatility {snap.volatility_20d_pct:.1f}%."
            )
            if news:
                parts.append("- **Relevant News & Filings:**")
                for n in news[:3]:
                    parts.append(f"  - [{n.credibility_tier}] {n.title} (*{n.source}*)")
            if target_inv and target_inv["symbol"] == sym:
                parts.append(f"- **Latest Investigation:** {target_inv['report']['beginner_summary']}")
        else:
            idx_lines = [f"{i.name}: {i.price:,.2f} ({i.change_percent:+.2f}%)" for i in overview.indices]
            parts.append(f"**Indian Market Overview {mode_tag}**")
            parts.append("- **Benchmarks:** " + " | ".join(idx_lines))
            parts.append(
                f"- **Breadth:** {overview.market_breadth['advancers']} advancers vs {overview.market_breadth['decliners']} decliners "
                "in the tracked NSE/BSE universe."
            )
            if alerts:
                parts.append(f"- **Recent Watchtower Alert:** {alerts[0]['title']} — {alerts[0]['explanation']}")
            top_sec = overview.sectors[0] if overview.sectors else None
            if top_sec:
                parts.append(
                    f"- **Most Active Sector:** {top_sec.sector} (avg {top_sec.avg_change_pct:+.2f}%, top mover {top_sec.top_mover})."
                )

        answer = "\n".join(parts)

    return AssistantResponse(
        answer=answer,
        sources_used=sources_used,
        grounded_symbols=mentioned,
        llm_mode=llm_mode,
        disclaimer=(
            "Grounded in MarketPilot platform records only. For educational & research awareness — not financial or investment advice."
        ),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
