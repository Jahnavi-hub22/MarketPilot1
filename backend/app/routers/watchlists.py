from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_user_optional
from app.data.historical_scenarios import INDIAN_STOCK_UNIVERSE
from app.db import get_db
from app.models.schemas import UserProfile, WatchlistCreate, WatchlistItem

router = APIRouter(prefix="/api/watchlists", tags=["Watchlists"])


@router.get("", response_model=list[WatchlistItem])
def list_watchlist(user: UserProfile = Depends(get_current_user_optional)):
    return get_db().list_watchlist(user.id)


@router.post("", response_model=WatchlistItem)
def add_or_update_watchlist(
    payload: WatchlistCreate,
    user: UserProfile = Depends(get_current_user_optional),
):
    sym = payload.symbol.upper().strip()
    if sym not in INDIAN_STOCK_UNIVERSE:
        raise HTTPException(status_code=404, detail=f"Unsupported symbol '{sym}'.")
    meta = INDIAN_STOCK_UNIVERSE[sym]
    return get_db().upsert_watchlist_item(
        user.id,
        {
            "symbol": sym,
            "company_name": meta["company_name"],
            "exchange": "NSE",
            "sector": meta["sector"],
            "volume_z_threshold": payload.volume_z_threshold,
            "price_z_threshold": payload.price_z_threshold,
            "volatility_ratio_threshold": payload.volatility_ratio_threshold,
            "auto_investigate": payload.auto_investigate,
        },
    )


@router.delete("/{symbol}")
def delete_watchlist_item(
    symbol: str,
    user: UserProfile = Depends(get_current_user_optional),
):
    removed = get_db().delete_watchlist_item(user.id, symbol.upper())
    if not removed:
        raise HTTPException(status_code=404, detail=f"{symbol.upper()} is not in your watchlist.")
    return {"removed": symbol.upper()}
