from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from typing import Optional

from app.config import get_active_data_mode
from app.data.historical_scenarios import INDIAN_STOCK_UNIVERSE
from app.data.knowledge_base import HISTORICAL_NEWS_FEED
from app.models.schemas import NewsItem

# Keyword-based transparent NLP classifier for live RSS items
_POSITIVE_WORDS = {"surge", "growth", "profit", "beat", "gain", "rally", "expansion", "approval", "deal", "record"}
_NEGATIVE_WORDS = {"drop", "fall", "slump", "breach", "cyber", "loss", "penalty", "fraud", "scam", "pressure", "decline", "cut"}


def _classify_rss_entry(title: str, summary: str) -> tuple[str, str, float, list[str]]:
    text = f"{title} {summary}".lower()
    pos = sum(1 for w in _POSITIVE_WORDS if w in text)
    neg = sum(1 for w in _NEGATIVE_WORDS if w in text)
    if pos > neg:
        sentiment, score = "positive", min(0.85, 0.25 + 0.15 * pos)
    elif neg > pos:
        sentiment, score = "negative", max(-0.85, -0.25 - 0.15 * neg)
    elif pos > 0 and neg > 0:
        sentiment, score = "mixed", 0.0
    else:
        sentiment, score = "neutral", 0.0

    category = "market"
    if any(k in text for k in ("cyber", "breach", "phishing", "malware", "scam", "hack")):
        category = "cybersecurity"
    elif any(k in text for k in ("rbi", "inflation", "cpi", "gdp", "repo", "mpc", "rupee")):
        category = "macro"
    elif any(k in text for k in ("sebi", "regulation", "circular", "compliance")):
        category = "regulation"
    elif any(k in text for k in ("q1", "q2", "q3", "q4", "profit", "margin", "results", "earnings")):
        category = "earnings"

    matched_syms = []
    for sym, meta in INDIAN_STOCK_UNIVERSE.items():
        short_name = meta["company_name"].split()[0].lower()
        if sym.lower() in text or short_name in text:
            matched_syms.append(sym)
    return category, sentiment, round(score, 2), matched_syms


def _fetch_live_indian_rss(limit: int = 12) -> list[NewsItem]:
    feeds = [
        ("Economic Times Markets", "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"),
        ("RBI Press Releases", "https://www.rbi.org.in/pressreleases_rss.xml"),
    ]
    items: list[NewsItem] = []
    try:
        import feedparser
        import httpx

        with httpx.Client(timeout=4.0, follow_redirects=True) as client:
            for source_name, url in feeds:
                try:
                    resp = client.get(url)
                    if resp.status_code != 200:
                        continue
                    parsed = feedparser.parse(resp.text)
                    for entry in parsed.entries[: limit // 2]:
                        title = str(getattr(entry, "title", "")).strip()
                        summary = str(getattr(entry, "summary", "")).strip()[:420]
                        link = str(getattr(entry, "link", url))
                        published = str(getattr(entry, "published", datetime.now(timezone.utc).isoformat()))
                        if not title:
                            continue
                        cat, sent, score, syms = _classify_rss_entry(title, summary)
                        uid = hashlib.md5(f"{source_name}:{title}".encode()).hexdigest()[:12]
                        items.append(
                            NewsItem(
                                id=f"rss-{uid}",
                                title=title,
                                summary=summary or "Financial news headline from public RSS feed.",
                                source=source_name,
                                url=link,
                                published_at=published,
                                category=cat,  # type: ignore[arg-type]
                                sentiment=sent,  # type: ignore[arg-type]
                                sentiment_score=score,
                                related_symbols=syms,
                                credibility_tier="official_filing" if "RBI" in source_name else "tier1_financial_media",
                                is_simulated_or_historical=False,
                            )
                        )
                except Exception:
                    continue
    except Exception:
        return []
    return items


def get_news_feed(symbol: Optional[str] = None, category: Optional[str] = None) -> list[NewsItem]:
    mode = get_active_data_mode()
    items: list[NewsItem] = []
    if mode == "live":
        items = _fetch_live_indian_rss(limit=14)

    # Always ensure rich historical/demo dispatches are available when in demo mode or when RSS yields few symbol matches
    if not items:
        items = [NewsItem(**row) for row in HISTORICAL_NEWS_FEED]
    elif symbol:
        # Append matching historical context labelled clearly if live RSS doesn't mention this specific ticker
        sym_up = symbol.upper()
        if not any(sym_up in i.related_symbols for i in items):
            items.extend([NewsItem(**row) for row in HISTORICAL_NEWS_FEED if sym_up in row["related_symbols"]])

    if symbol:
        sym_up = symbol.upper()
        filtered = [i for i in items if sym_up in i.related_symbols]
        items = filtered if filtered else items[:4]
    if category and category != "all":
        items = [i for i in items if i.category == category]
    return items
