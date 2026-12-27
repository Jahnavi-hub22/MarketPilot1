from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from app.data.historical_scenarios import DEMO_SCENARIOS, INDIAN_STOCK_UNIVERSE
from app.models.schemas import MarketOverviewResponse
from app.providers.market_provider import (
    build_stock_snapshot,
    get_enriched_ohlcv,
    get_index_history,
    get_market_overview,
)

router = APIRouter(prefix="/api/market", tags=["Market Intelligence"])


@router.get("/overview", response_model=MarketOverviewResponse)
def market_overview(scenario_id: Optional[str] = Query(default=None)):
    return get_market_overview(scenario_id=scenario_id)


@router.get("/indices/{index_key}/history")
def index_history(index_key: str, days: int = Query(default=45, ge=10, le=120)):
    try:
        rows, prov = get_index_history(index_key, days=days)
        return {"index": index_key.upper(), "series": rows, "provenance": prov.model_dump()}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/stocks")
def list_supported_stocks():
    return [
        {
            "symbol": meta["symbol"],
            "nse_ticker": meta["nse_ticker"],
            "bse_code": meta["bse_code"],
            "company_name": meta["company_name"],
            "sector": meta["sector"],
            "industry": meta["industry"],
        }
        for meta in INDIAN_STOCK_UNIVERSE.values()
    ]


@router.get("/stocks/{symbol}/history")
def stock_history(
    symbol: str,
    days: int = Query(default=60, ge=25, le=120),
    scenario_id: Optional[str] = Query(default=None),
):
    try:
        snap = build_stock_snapshot(symbol, scenario_id=scenario_id)
        points, prov = get_enriched_ohlcv(symbol, days=days, scenario_id=scenario_id)
        return {
            "snapshot": snap.model_dump(),
            "series": [p.model_dump() for p in points],
            "provenance": prov.model_dump(),
        }
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/scenarios")
def list_demo_scenarios():
    return list(DEMO_SCENARIOS.values())
