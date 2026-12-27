from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
import numpy as np
import pandas as pd

from app.auth import get_current_user_optional
from app.data.historical_scenarios import INDIAN_STOCK_UNIVERSE
from app.db import get_db
from app.models.schemas import (
    PortfolioAnalytics,
    PortfolioHoldingInput,
    PortfolioHoldingView,
    UserProfile,
)
from app.providers.base import make_provenance
from app.providers.market_provider import build_stock_snapshot, get_stock_ohlcv

router = APIRouter(prefix="/api/portfolio", tags=["Portfolio Risk Awareness"])


def _build_portfolio_analytics(user_id: str) -> PortfolioAnalytics:
    db = get_db()
    raw_holdings = db.list_portfolio(user_id)
    if not raw_holdings:
        prov = make_provenance("historical_replay", "MarketPilot Portfolio Risk Engine")
        return PortfolioAnalytics(
            holdings=[],
            total_invested=0.0,
            total_current_value=0.0,
            total_pnl=0.0,
            total_pnl_pct=0.0,
            sector_exposure=[],
            concentration_hhi=0.0,
            concentration_label="Diversified",
            top_holding_weight_pct=0.0,
            estimated_portfolio_volatility_pct=0.0,
            historical_series=[],
            risk_notes=["Add hypothetical holdings to analyse sector exposure, concentration HHI, and historical volatility."],
            disclaimer="Educational hypothetical portfolio awareness only. MarketPilot does not execute trades or predict guaranteed returns.",
            provenance=prov,
        )

    views: list[PortfolioHoldingView] = []
    snapshots = {}
    price_frames: list[pd.Series] = []
    any_live = False

    for h in raw_holdings:
        sym = h["symbol"]
        if sym not in INDIAN_STOCK_UNIVERSE:
            continue
        snap = build_stock_snapshot(sym)
        snapshots[sym] = snap
        if snap.provenance.is_live:
            any_live = True
        invested = float(h["quantity"]) * float(h["average_buy_price"])
        current_val = float(h["quantity"]) * snap.price
        pnl = current_val - invested
        pnl_pct = (pnl / invested * 100.0) if invested > 0 else 0.0
        views.append(
            PortfolioHoldingView(
                id=h["id"],
                symbol=sym,
                company_name=snap.company_name,
                sector=snap.sector,
                quantity=float(h["quantity"]),
                average_buy_price=float(h["average_buy_price"]),
                current_price=snap.price,
                invested_value=round(invested, 2),
                current_value=round(current_val, 2),
                unrealized_pnl=round(pnl, 2),
                unrealized_pnl_pct=round(pnl_pct, 2),
                allocation_pct=0.0,
                volatility_20d_pct=snap.volatility_20d_pct,
                notes=h.get("notes", ""),
            )
        )
        rows, _ = get_stock_ohlcv(sym, days=45)
        df = pd.DataFrame(rows).set_index("date")["close"] * float(h["quantity"])
        df.name = sym
        price_frames.append(df)

    total_invested = round(sum(v.invested_value for v in views), 2)
    total_current = round(sum(v.current_value for v in views), 2)
    total_pnl = round(total_current - total_invested, 2)
    total_pnl_pct = round((total_pnl / total_invested * 100.0) if total_invested > 0 else 0.0, 2)

    sector_map: dict[str, float] = {}
    for v in views:
        v.allocation_pct = round((v.current_value / total_current * 100.0) if total_current > 0 else 0.0, 2)
        sector_map[v.sector] = sector_map.get(v.sector, 0.0) + v.current_value

    sector_exposure = [
        {
            "sector": sec,
            "value": round(val, 2),
            "weight_pct": round((val / total_current * 100.0) if total_current > 0 else 0.0, 2),
        }
        for sec, val in sorted(sector_map.items(), key=lambda x: x[1], reverse=True)
    ]

    # Herfindahl-Hirschman Index (0 to 10,000)
    hhi = round(sum((v.allocation_pct) ** 2 for v in views), 1)
    if hhi >= 2500:
        conc_label = "High Concentration"
    elif hhi >= 1500:
        conc_label = "Moderate Concentration"
    else:
        conc_label = "Diversified"

    top_weight = max((v.allocation_pct for v in views), default=0.0)

    # Historical portfolio curve & realized volatility
    hist_series: list[dict] = []
    est_vol = 0.0
    if price_frames:
        combined = pd.concat(price_frames, axis=1).ffill().dropna()
        if not combined.empty:
            port_val = combined.sum(axis=1)
            rets = port_val.pct_change().dropna()
            if len(rets) >= 5:
                est_vol = round(float(rets.std(ddof=0) * np.sqrt(252) * 100.0), 2)
            for dt, val in port_val.items():
                hist_series.append({"date": str(dt), "portfolio_value": round(float(val), 2)})

    risk_notes: list[str] = []
    if top_weight >= 35.0:
        top_sym = max(views, key=lambda x: x.allocation_pct).symbol
        risk_notes.append(f"Single-stock concentration: {top_sym} accounts for {top_weight:.1f}% of portfolio value.")
    if sector_exposure and sector_exposure[0]["weight_pct"] >= 45.0:
        risk_notes.append(
            f"Sector concentration: {sector_exposure[0]['sector']} represents {sector_exposure[0]['weight_pct']:.1f}% of exposure."
        )
    if est_vol >= 22.0:
        risk_notes.append(f"Elevated historical volatility ({est_vol:.1f}% annualized over the 45-session window).")
    if not risk_notes:
        risk_notes.append("Holdings show balanced weight distribution across currently tracked positions.")

    prov = make_provenance(
        "live_delayed" if any_live else "historical_replay",
        "Yahoo Finance Delayed Valuation" if any_live else "MarketPilot Historical Baseline Valuation",
    )

    return PortfolioAnalytics(
        holdings=views,
        total_invested=total_invested,
        total_current_value=total_current,
        total_pnl=total_pnl,
        total_pnl_pct=total_pnl_pct,
        sector_exposure=sector_exposure,
        concentration_hhi=hhi,
        concentration_label=conc_label,
        top_holding_weight_pct=round(top_weight, 2),
        estimated_portfolio_volatility_pct=est_vol,
        historical_series=hist_series,
        risk_notes=risk_notes,
        disclaimer=(
            "Educational & risk-awareness simulation only. MarketPilot does NOT execute trades, provide personalized "
            "investment advice, or guarantee future returns."
        ),
        provenance=prov,
    )


@router.get("", response_model=PortfolioAnalytics)
def get_portfolio(user: UserProfile = Depends(get_current_user_optional)):
    return _build_portfolio_analytics(user.id)


@router.post("/holdings", response_model=PortfolioAnalytics)
def upsert_holding(
    payload: PortfolioHoldingInput,
    user: UserProfile = Depends(get_current_user_optional),
):
    sym = payload.symbol.upper().strip()
    if sym not in INDIAN_STOCK_UNIVERSE:
        raise HTTPException(status_code=404, detail=f"Unsupported symbol '{sym}'.")
    meta = INDIAN_STOCK_UNIVERSE[sym]
    get_db().upsert_portfolio_holding(
        user.id,
        {
            "symbol": sym,
            "company_name": meta["company_name"],
            "sector": meta["sector"],
            "quantity": payload.quantity,
            "average_buy_price": payload.average_buy_price,
            "notes": payload.notes,
        },
    )
    return _build_portfolio_analytics(user.id)


@router.delete("/holdings/{symbol}", response_model=PortfolioAnalytics)
def remove_holding(
    symbol: str,
    user: UserProfile = Depends(get_current_user_optional),
):
    get_db().delete_portfolio_holding(user.id, symbol.upper())
    return _build_portfolio_analytics(user.id)
