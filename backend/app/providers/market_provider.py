from __future__ import annotations

from functools import lru_cache
import time
from typing import Any, Optional

import numpy as np
import pandas as pd

from app.config import get_active_data_mode
from app.data.historical_scenarios import (
    DEMO_SCENARIOS,
    INDIAN_STOCK_UNIVERSE,
    generate_historical_series,
    generate_index_series,
)
from app.models.schemas import (
    IndexQuote,
    MarketOverviewResponse,
    OHLCVPoint,
    ProvenanceMeta,
    SectorPerformance,
    StockSnapshot,
)
from app.providers.base import make_provenance

# Simple in-memory TTL cache for live Yahoo Finance calls so UI refreshes stay snappy
_LIVE_CACHE: dict[str, tuple[float, Any]] = {}
_CACHE_TTL_SEC = 180.0


def _get_cached(key: str) -> Any | None:
    entry = _LIVE_CACHE.get(key)
    if not entry:
        return None
    ts, val = entry
    if time.time() - ts > _CACHE_TTL_SEC:
        _LIVE_CACHE.pop(key, None)
        return None
    return val


def _set_cached(key: str, val: Any) -> None:
    _LIVE_CACHE[key] = (time.time(), val)


def _fetch_yfinance_history(ticker: str, period: str = "3mo") -> Optional[list[dict[str, Any]]]:
    cached = _get_cached(f"yf:{ticker}:{period}")
    if cached is not None:
        return cached
    try:
        import yfinance as yf

        df = yf.Ticker(ticker).history(period=period, interval="1d", auto_adjust=False)
        if df is None or df.empty or len(df) < 10:
            return None
        df = df.dropna(subset=["Close", "Volume"])
        rows: list[dict[str, Any]] = []
        for idx, row in df.iterrows():
            rows.append(
                {
                    "date": idx.strftime("%Y-%m-%d"),
                    "open": round(float(row["Open"]), 2),
                    "high": round(float(row["High"]), 2),
                    "low": round(float(row["Low"]), 2),
                    "close": round(float(row["Close"]), 2),
                    "volume": int(row["Volume"]),
                }
            )
        if len(rows) >= 10:
            _set_cached(f"yf:{ticker}:{period}", rows)
            return rows
    except Exception:
        return None
    return None


def get_stock_ohlcv(
    symbol: str,
    days: int = 60,
    scenario_id: Optional[str] = None,
) -> tuple[list[dict[str, Any]], ProvenanceMeta]:
    sym = symbol.upper().strip()
    if sym not in INDIAN_STOCK_UNIVERSE:
        raise KeyError(f"Unsupported symbol '{sym}'. Supported NSE/BSE symbols: {', '.join(INDIAN_STOCK_UNIVERSE)}")

    mode = get_active_data_mode()
    # If a specific historical scenario is requested, always use historical replay for deterministic demo
    if mode == "live" and not scenario_id:
        nse_ticker = INDIAN_STOCK_UNIVERSE[sym]["nse_ticker"]
        live_rows = _fetch_yfinance_history(nse_ticker, period="3mo")
        if live_rows:
            return live_rows[-days:], make_provenance("live_delayed", f"Yahoo Finance ({nse_ticker})")

    rows = generate_historical_series(sym, days=days, scenario_id=scenario_id)
    source = (
        f"MarketPilot Historical Replay ({DEMO_SCENARIOS[scenario_id]['event_date_reference']})"
        if scenario_id and scenario_id in DEMO_SCENARIOS
        else f"MarketPilot Historical Baseline Dataset ({INDIAN_STOCK_UNIVERSE[sym]['nse_ticker']})"
    )
    return rows, make_provenance("historical_replay", source)


def get_index_quote(index_key: str) -> IndexQuote:
    key = index_key.upper()
    mapping = {
        "NIFTY50": {"yf": "^NSEI", "name": "NIFTY 50", "exchange": "NSE", "sym": "^NSEI"},
        "SENSEX": {"yf": "^BSESN", "name": "S&P BSE SENSEX", "exchange": "BSE", "sym": "^BSESN"},
    }[key]
    mode = get_active_data_mode()
    rows: Optional[list[dict[str, Any]]] = None
    prov: Optional[ProvenanceMeta] = None

    if mode == "live":
        rows = _fetch_yfinance_history(mapping["yf"], period="1mo")
        if rows and len(rows) >= 2:
            prov = make_provenance("live_delayed", f"Yahoo Finance ({mapping['yf']})")

    if not rows or len(rows) < 2:
        rows = generate_index_series(key, days=30)
        prov = make_provenance("historical_replay", f"MarketPilot Historical Replay ({mapping['name']})")

    latest = rows[-1]
    prev = rows[-2]
    change = round(latest["close"] - prev["close"], 2)
    chg_pct = round((change / prev["close"]) * 100.0, 2) if prev["close"] else 0.0

    return IndexQuote(
        symbol=mapping["sym"],
        name=mapping["name"],
        exchange=mapping["exchange"],
        price=latest["close"],
        change=change,
        change_percent=chg_pct,
        day_high=latest["high"],
        day_low=latest["low"],
        previous_close=prev["close"],
        volume=latest.get("volume"),
        provenance=prov,
    )


def get_index_history(index_key: str, days: int = 45) -> tuple[list[dict[str, Any]], ProvenanceMeta]:
    key = index_key.upper()
    mapping = {"NIFTY50": "^NSEI", "SENSEX": "^BSESN"}
    if key not in mapping:
        raise KeyError(f"Unknown index {index_key}")
    mode = get_active_data_mode()
    if mode == "live":
        rows = _fetch_yfinance_history(mapping[key], period="3mo")
        if rows:
            return rows[-days:], make_provenance("live_delayed", f"Yahoo Finance ({mapping[key]})")
    rows = generate_index_series(key, days=days)
    return rows, make_provenance("historical_replay", f"MarketPilot Historical Replay ({key})")


def build_stock_snapshot(symbol: str, scenario_id: Optional[str] = None) -> StockSnapshot:
    meta = INDIAN_STOCK_UNIVERSE[symbol.upper()]
    rows, prov = get_stock_ohlcv(symbol, days=60, scenario_id=scenario_id)
    df = pd.DataFrame(rows)
    df["return"] = df["close"].pct_change()
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    avg_vol_20 = int(df["volume"].iloc[-21:-1].mean()) if len(df) > 21 else int(df["volume"].mean())
    avg_vol_20 = max(avg_vol_20, 1)
    vol_ratio = round(float(latest["volume"]) / avg_vol_20, 2)
    vol_20d = float(df["return"].iloc[-20:].std() * np.sqrt(252) * 100.0) if len(df) >= 20 else 18.0
    change = round(float(latest["close"] - prev["close"]), 2)
    chg_pct = round((change / float(prev["close"])) * 100.0, 2) if float(prev["close"]) else 0.0

    return StockSnapshot(
        symbol=meta["symbol"],
        nse_ticker=meta["nse_ticker"],
        bse_code=meta["bse_code"],
        company_name=meta["company_name"],
        sector=meta["sector"],
        exchange="NSE",
        price=round(float(latest["close"]), 2),
        change=change,
        change_percent=chg_pct,
        volume=int(latest["volume"]),
        avg_volume_20d=avg_vol_20,
        volume_ratio=vol_ratio,
        day_high=round(float(latest["high"]), 2),
        day_low=round(float(latest["low"]), 2),
        market_cap_cr=meta["market_cap_cr"],
        pe_ratio=meta.get("pe_ratio"),
        week_52_high=meta["week_52_high"],
        week_52_low=meta["week_52_low"],
        volatility_20d_pct=round(float(0.0 if np.isnan(vol_20d) else vol_20d), 2),
        provenance=prov,
    )


def get_market_overview(scenario_id: Optional[str] = None) -> MarketOverviewResponse:
    indices = [get_index_quote("NIFTY50"), get_index_quote("SENSEX")]
    stocks = [build_stock_snapshot(sym, scenario_id=scenario_id) for sym in INDIAN_STOCK_UNIVERSE]

    # Sector aggregation
    by_sector: dict[str, list[StockSnapshot]] = {}
    for s in stocks:
        by_sector.setdefault(s.sector, []).append(s)

    sectors: list[SectorPerformance] = []
    for sec, items in by_sector.items():
        avg_chg = round(sum(i.change_percent for i in items) / len(items), 2)
        tot_vol = sum(i.volume for i in items)
        adv = sum(1 for i in items if i.change_percent >= 0)
        dec = len(items) - adv
        top = max(items, key=lambda x: abs(x.change_percent))
        unusual_cnt = sum(1 for i in items if i.volume_ratio >= 2.0 or abs(i.change_percent) >= 3.0)
        sectors.append(
            SectorPerformance(
                sector=sec,
                avg_change_pct=avg_chg,
                total_volume=tot_vol,
                advancers=adv,
                decliners=dec,
                top_mover=top.symbol,
                top_mover_change_pct=top.change_percent,
                unusual_activity_count=unusual_cnt,
            )
        )
    sectors.sort(key=lambda x: abs(x.avg_change_pct), reverse=True)

    adv_total = sum(1 for s in stocks if s.change_percent >= 0)
    dec_total = len(stocks) - adv_total
    mode = get_active_data_mode()
    any_live = any(s.provenance.is_live for s in stocks)
    prov = (
        make_provenance("live_delayed", "Yahoo Finance NSE/BSE Delayed Quotes")
        if (mode == "live" and any_live)
        else make_provenance("historical_replay", "MarketPilot Indian Market Historical Replay Dataset")
    )

    note = (
        "Live/Delayed NSE & BSE market feed active via Yahoo Finance."
        if prov.is_live
        else "DEMO / HISTORICAL REPLAY MODE ACTIVE: Displaying documented historical baseline data for educational intelligence."
    )
    if scenario_id and scenario_id in DEMO_SCENARIOS:
        note = f"ACTIVE SCENARIO REPLAY: {DEMO_SCENARIOS[scenario_id]['title']}"

    return MarketOverviewResponse(
        indices=indices,
        stocks=stocks,
        sectors=sectors,
        market_breadth={"advancers": adv_total, "decliners": dec_total, "total": len(stocks)},
        market_status_note=note,
        provenance=prov,
    )


def get_enriched_ohlcv(symbol: str, days: int = 60, scenario_id: Optional[str] = None) -> tuple[list[OHLCVPoint], ProvenanceMeta]:
    rows, prov = get_stock_ohlcv(symbol, days=days, scenario_id=scenario_id)
    df = pd.DataFrame(rows)
    df["return_pct"] = df["close"].pct_change() * 100.0
    df["roll_vol_20"] = df["volume"].rolling(20, min_periods=5).mean().shift(1)
    df["roll_std_20"] = df["volume"].rolling(20, min_periods=5).std(ddof=0).shift(1)
    df["vol_z"] = (df["volume"] - df["roll_vol_20"]) / df["roll_std_20"].replace(0, np.nan)

    points: list[OHLCVPoint] = []
    for _, row in df.iterrows():
        vz = None if pd.isna(row["vol_z"]) else round(float(row["vol_z"]), 2)
        rv = None if pd.isna(row["roll_vol_20"]) else round(float(row["roll_vol_20"]), 0)
        rp = None if pd.isna(row["return_pct"]) else round(float(row["return_pct"]), 2)
        points.append(
            OHLCVPoint(
                date=str(row["date"]),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=int(row["volume"]),
                rolling_avg_volume_20=rv,
                volume_z_score=vz,
                return_pct=rp,
                is_anomaly=bool((vz is not None and abs(vz) >= 2.3) or (rp is not None and abs(rp) >= 3.5)),
            )
        )
    return points, prov
