from __future__ import annotations

from datetime import datetime, timezone
import time
import uuid

from app.agents.state import InvestigationState
from app.providers.news_provider import get_news_feed


def news_intelligence_agent(state: InvestigationState) -> dict:
    t0 = time.perf_counter()
    sym = state["symbol"]
    news_items = get_news_feed(symbol=sym)

    credible = [n for n in news_items if n.credibility_tier != "unverified_social"]
    unverified = [n for n in news_items if n.credibility_tier == "unverified_social"]

    avg_sent = (
        round(sum(n.sentiment_score for n in credible) / len(credible), 2)
        if credible
        else 0.0
    )

    new_evidence = []
    for item in news_items[:4]:
        is_unverified = item.credibility_tier == "unverified_social"
        new_evidence.append(
            {
                "id": f"ev-news-{uuid.uuid4().hex[:8]}",
                "agent_name": "Agent 2: News Intelligence Agent",
                "category": "news",
                "claim_type": "hypothesis" if is_unverified else "verified_fact",
                "summary": f"[{item.category.upper()} | {item.sentiment.upper()}] {item.title} — {item.summary}",
                "source_name": item.source,
                "source_url": item.url,
                "timestamp": item.published_at,
                "credibility": "unverified" if is_unverified else ("high" if item.credibility_tier == "official_filing" else "medium"),
                "supports_explanation": (
                    "Excluded from verified facts because source is unverified social media."
                    if is_unverified
                    else "Provides contextual financial/corporate news alignment."
                ),
            }
        )

    summary = (
        f"Collected {len(news_items)} news items for {sym}: {len(credible)} credible/filing dispatches "
        f"(avg sentiment {avg_sent:+.2f}) and {len(unverified)} unverified social rumour item(s) isolated."
    )
    dur = max(1, int((time.perf_counter() - t0) * 1000))
    trace = {
        "agent_name": "Agent 2: News Intelligence Agent",
        "role": "News Classification, Sentiment & Source Tiering",
        "status": "completed",
        "duration_ms": dur,
        "summary": summary,
        "key_findings": [f"{i.credibility_tier}: {i.title}" for i in news_items[:3]] or ["No symbol-specific dispatches found."],
        "evidence_count": len(new_evidence),
    }

    return {
        "news_findings": {
            "summary": summary,
            "credible_count": len(credible),
            "unverified_count": len(unverified),
            "avg_sentiment": avg_sent,
            "headlines": [n.model_dump() for n in news_items[:5]],
        },
        "evidence_items": [*(state.get("evidence_items") or []), *new_evidence],
        "agent_traces": [*(state.get("agent_traces") or []), trace],
    }
