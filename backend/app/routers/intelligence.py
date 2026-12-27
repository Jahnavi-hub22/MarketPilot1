from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from app.data.historical_scenarios import INDIAN_STOCK_UNIVERSE
from app.data.knowledge_base import COMPANY_PROFILES
from app.models.schemas import CompanyProfile, CyberIncident, EconomicIndicator, NewsItem
from app.providers.cyber_provider import get_cyber_incidents
from app.providers.economic_provider import get_economic_indicators
from app.providers.news_provider import get_news_feed

router = APIRouter(prefix="/api/intelligence", tags=["Domain Intelligence Centres"])


@router.get("/news", response_model=list[NewsItem])
def news_intelligence(
    symbol: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
):
    return get_news_feed(symbol=symbol, category=category)


@router.get("/economic", response_model=list[EconomicIndicator])
def economic_intelligence(symbol: Optional[str] = Query(default=None)):
    return get_economic_indicators(symbol=symbol)


@router.get("/cyber", response_model=list[CyberIncident])
def cyber_intelligence(
    symbol: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
):
    return get_cyber_incidents(symbol=symbol, category=category)


@router.get("/business", response_model=list[CompanyProfile])
def list_business_profiles():
    out: list[CompanyProfile] = []
    for sym, meta in INDIAN_STOCK_UNIVERSE.items():
        if sym in COMPANY_PROFILES:
            out.append(CompanyProfile(**COMPANY_PROFILES[sym]))
        else:
            out.append(
                CompanyProfile(
                    symbol=sym,
                    company_name=meta["company_name"],
                    exchange="NSE / BSE",
                    sector=meta["sector"],
                    industry=meta["industry"],
                    headquarters="India",
                    business_summary=f"{meta['company_name']} is a major listed company in India's {meta['industry']} industry.",
                    revenue_segments=[meta["industry"]],
                    key_operational_risks=[
                        f"Sector demand and margin cyclicality in {meta['sector']}",
                        "Regulatory and macroeconomic rate sensitivity",
                    ],
                    recent_announcements=[],
                    cyber_exposure_profile="Standard enterprise digital infrastructure and regulatory compliance obligations.",
                    fundamentals={"market_cap_cr": meta["market_cap_cr"], "pe_ratio": meta.get("pe_ratio")},
                )
            )
    return out


@router.get("/business/{symbol}", response_model=CompanyProfile)
def get_business_profile(symbol: str):
    sym = symbol.upper().strip()
    if sym not in INDIAN_STOCK_UNIVERSE:
        raise HTTPException(status_code=404, detail=f"Unsupported symbol '{sym}'.")
    if sym in COMPANY_PROFILES:
        return CompanyProfile(**COMPANY_PROFILES[sym])
    meta = INDIAN_STOCK_UNIVERSE[sym]
    return CompanyProfile(
        symbol=sym,
        company_name=meta["company_name"],
        exchange="NSE / BSE",
        sector=meta["sector"],
        industry=meta["industry"],
        headquarters="India",
        business_summary=f"{meta['company_name']} operates in the {meta['industry']} sector on NSE/BSE.",
        revenue_segments=[meta["industry"]],
        key_operational_risks=[f"Macro & demand sensitivity in {meta['sector']}"],
        recent_announcements=[],
        cyber_exposure_profile="Subject to CERT-In and sector digital resilience directives.",
        fundamentals={"market_cap_cr": meta["market_cap_cr"], "pe_ratio": meta.get("pe_ratio")},
    )
