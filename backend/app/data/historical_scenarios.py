from __future__ import annotations

from datetime import date, timedelta
import math
from typing import Any


# Curated Indian equities universe (NSE/BSE) used for Watchtower, Demo Replay & Live Yahoo Finance mapping
INDIAN_STOCK_UNIVERSE: dict[str, dict[str, Any]] = {
    "HDFCBANK": {
        "symbol": "HDFCBANK",
        "nse_ticker": "HDFCBANK.NS",
        "bse_code": "500180",
        "company_name": "HDFC Bank Ltd",
        "sector": "Banking & Financial Services",
        "industry": "Private Sector Banks",
        "base_price": 1642.50,
        "base_volume": 16_400_000,
        "market_cap_cr": 12_48_500.0,
        "pe_ratio": 18.9,
        "week_52_high": 1794.0,
        "week_52_low": 1363.5,
        "daily_drift": 0.0004,
        "daily_vol": 0.011,
    },
    "INFY": {
        "symbol": "INFY",
        "nse_ticker": "INFY.NS",
        "bse_code": "500209",
        "company_name": "Infosys Ltd",
        "sector": "Information Technology",
        "industry": "IT Consulting & Software Services",
        "base_price": 1835.40,
        "base_volume": 6_850_000,
        "market_cap_cr": 7_62_100.0,
        "pe_ratio": 27.4,
        "week_52_high": 1991.0,
        "week_52_low": 1358.0,
        "daily_drift": 0.0006,
        "daily_vol": 0.013,
    },
    "RELIANCE": {
        "symbol": "RELIANCE",
        "nse_ticker": "RELIANCE.NS",
        "bse_code": "500325",
        "company_name": "Reliance Industries Ltd",
        "sector": "Energy & Conglomerates",
        "industry": "Refining, Telecom & Retail",
        "base_price": 1295.80,
        "base_volume": 11_200_000,
        "market_cap_cr": 17_54_000.0,
        "pe_ratio": 25.1,
        "week_52_high": 1608.9,
        "week_52_low": 1217.0,
        "daily_drift": 0.0003,
        "daily_vol": 0.012,
    },
    "TCS": {
        "symbol": "TCS",
        "nse_ticker": "TCS.NS",
        "bse_code": "532540",
        "company_name": "Tata Consultancy Services Ltd",
        "sector": "Information Technology",
        "industry": "IT Consulting & Software Services",
        "base_price": 4125.00,
        "base_volume": 2_450_000,
        "market_cap_cr": 14_92_300.0,
        "pe_ratio": 30.2,
        "week_52_high": 4592.25,
        "week_52_low": 3591.5,
        "daily_drift": 0.0004,
        "daily_vol": 0.011,
    },
    "ICICIBANK": {
        "symbol": "ICICIBANK",
        "nse_ticker": "ICICIBANK.NS",
        "bse_code": "532174",
        "company_name": "ICICI Bank Ltd",
        "sector": "Banking & Financial Services",
        "industry": "Private Sector Banks",
        "base_price": 1278.60,
        "base_volume": 12_800_000,
        "market_cap_cr": 9_01_400.0,
        "pe_ratio": 19.4,
        "week_52_high": 1362.0,
        "week_52_low": 985.0,
        "daily_drift": 0.0005,
        "daily_vol": 0.012,
    },
    "SBIN": {
        "symbol": "SBIN",
        "nse_ticker": "SBIN.NS",
        "bse_code": "500112",
        "company_name": "State Bank of India",
        "sector": "Banking & Financial Services",
        "industry": "Public Sector Banks",
        "base_price": 824.30,
        "base_volume": 15_600_000,
        "market_cap_cr": 7_35_800.0,
        "pe_ratio": 10.8,
        "week_52_high": 912.0,
        "week_52_low": 600.65,
        "daily_drift": 0.0004,
        "daily_vol": 0.014,
    },
    "TATAMOTORS": {
        "symbol": "TATAMOTORS",
        "nse_ticker": "TATAMOTORS.NS",
        "bse_code": "500570",
        "company_name": "Tata Motors Ltd",
        "sector": "Automobiles",
        "industry": "Passenger & Commercial Vehicles",
        "base_price": 788.40,
        "base_volume": 13_400_000,
        "market_cap_cr": 2_90_100.0,
        "pe_ratio": 9.6,
        "week_52_high": 1179.0,
        "week_52_low": 717.7,
        "daily_drift": -0.0002,
        "daily_vol": 0.016,
    },
    "BHARTIARTL": {
        "symbol": "BHARTIARTL",
        "nse_ticker": "BHARTIARTL.NS",
        "bse_code": "532454",
        "company_name": "Bharti Airtel Ltd",
        "sector": "Telecom",
        "industry": "Wireless & Enterprise Telecom",
        "base_price": 1592.20,
        "base_volume": 5_900_000,
        "market_cap_cr": 9_07_500.0,
        "pe_ratio": 54.2,
        "week_52_high": 1779.0,
        "week_52_low": 989.0,
        "daily_drift": 0.0006,
        "daily_vol": 0.013,
    },
    "SUNPHARMA": {
        "symbol": "SUNPHARMA",
        "nse_ticker": "SUNPHARMA.NS",
        "bse_code": "524715",
        "company_name": "Sun Pharmaceutical Industries Ltd",
        "sector": "Healthcare & Pharma",
        "industry": "Specialty & Generic Pharmaceuticals",
        "base_price": 1812.75,
        "base_volume": 2_600_000,
        "market_cap_cr": 4_34_900.0,
        "pe_ratio": 38.6,
        "week_52_high": 1960.35,
        "week_52_low": 1208.0,
        "daily_drift": 0.0005,
        "daily_vol": 0.011,
    },
    "ITC": {
        "symbol": "ITC",
        "nse_ticker": "ITC.NS",
        "bse_code": "500875",
        "company_name": "ITC Ltd",
        "sector": "FMCG & Consumer",
        "industry": "Diversified FMCG",
        "base_price": 476.90,
        "base_volume": 14_200_000,
        "market_cap_cr": 5_96_400.0,
        "pe_ratio": 28.4,
        "week_52_high": 528.5,
        "week_52_low": 399.35,
        "daily_drift": 0.0002,
        "daily_vol": 0.009,
    },
    "LT": {
        "symbol": "LT",
        "nse_ticker": "LT.NS",
        "bse_code": "500510",
        "company_name": "Larsen & Toubro Ltd",
        "sector": "Infrastructure & Capital Goods",
        "industry": "Engineering & Construction",
        "base_price": 3565.00,
        "base_volume": 2_300_000,
        "market_cap_cr": 4_89_900.0,
        "pe_ratio": 34.8,
        "week_52_high": 3963.5,
        "week_52_low": 3175.0,
        "daily_drift": 0.0004,
        "daily_vol": 0.012,
    },
    "CDSL": {
        "symbol": "CDSL",
        "nse_ticker": "CDSL.NS",
        "bse_code": "540673",
        "company_name": "Central Depository Services (India) Ltd",
        "sector": "Capital Markets",
        "industry": "Depositories & Market Infrastructure",
        "base_price": 1618.40,
        "base_volume": 3_400_000,
        "market_cap_cr": 33_820.0,
        "pe_ratio": 58.1,
        "week_52_high": 1989.8,
        "week_52_low": 880.0,
        "daily_drift": 0.0008,
        "daily_vol": 0.018,
    },
}


# Documented Historical Demo Scenarios (clearly labelled as Historical Replay / Demo)
DEMO_SCENARIOS: dict[str, dict[str, Any]] = {
    "hdfcbank_nim_volume_shock": {
        "id": "hdfcbank_nim_volume_shock",
        "symbol": "HDFCBANK",
        "title": "HDFC Bank — Post-Earnings NIM Reaction & 4.1x Volume Spike (Historical Replay: Jan 2024 Pattern)",
        "event_date_reference": "Historical Reference Pattern: Jan 17, 2024 (NSE/BSE)",
        "summary": (
            "Replays a documented high-volume session on HDFC Bank where trading volume expanded >4x above the 20-day "
            "rolling average alongside a sharp ~8% single-session repricing following Q3 margin & deposit-growth disclosures."
        ),
        "anomaly_override": {
            "return_pct": -0.0785,
            "volume_multiplier": 4.15,
            "intraday_range_pct": 0.052,
        },
        "documented_context": [
            "Q3 FY24 disclosure showed Net Interest Margin (NIM) compression (~3.4% vs ~3.6% prior expectations) post HDFC Ltd merger.",
            "Credit-deposit ratio elevated near ~110%, spotlighting retail deposit mobilization costs under tight RBI liquidity.",
            "Institutional block rebalancing and FII outflow commentary amplified NSE/BSE cash and derivatives turnover.",
        ],
    },
    "infy_cyber_disclosure_reaction": {
        "id": "infy_cyber_disclosure_reaction",
        "symbol": "INFY",
        "title": "Infosys — Subsidiary Cyber Incident & Operational Resilience Review (Historical Replay: Nov 2023 Pattern)",
        "event_date_reference": "Historical Reference Pattern: Nov 2023 US Subsidiary Incident Disclosure",
        "summary": (
            "Demonstrates cross-domain Market + Cybersecurity + Business Intelligence correlation when a listed IT major "
            "discloses a subsidiary cybersecurity incident (Infosys McCamish Systems) alongside elevated options & cash volume."
        ),
        "anomaly_override": {
            "return_pct": -0.0365,
            "volume_multiplier": 3.15,
            "intraday_range_pct": 0.041,
        },
        "documented_context": [
            "Publicly disclosed cybersecurity event at US-based subsidiary Infosys McCamish Systems affecting certain applications.",
            "Company engaged external cybersecurity specialists and notified relevant authorities; operational containment initiated.",
            "Analysts evaluated potential SLA, remediation cost, and BFSI client-trust implications vs contained revenue share.",
        ],
    },
    "cdsl_retail_surge_scam_advisory": {
        "id": "cdsl_retail_surge_scam_advisory",
        "symbol": "CDSL",
        "title": "CDSL — Record Demat Volume Surge & Impersonation Scam Advisories (Historical Replay Pattern)",
        "event_date_reference": "Historical Reference Pattern: 2024 Retail Capital Market Surge & SEBI/CERT-In Advisories",
        "summary": (
            "Demonstrates unusual positive momentum (+6.4% move, 3.4x volume) on market-infrastructure stock alongside "
            "regulatory reminders on fake demat/investment scam apps impersonating Indian market institutions."
        ),
        "anomaly_override": {
            "return_pct": 0.0640,
            "volume_multiplier": 3.45,
            "intraday_range_pct": 0.058,
        },
        "documented_context": [
            "SEBI and exchange data showed record retail demat account additions crossing milestone thresholds.",
            "Concurrent SEBI/CERT-In consumer advisories warned investors against fraudulent Telegram/WhatsApp 'institutional block' apps.",
            "Volume expansion also coincided with broader midcap capital-market basket rotation.",
        ],
    },
}


def _trading_days(n_days: int, end_date: date | None = None) -> list[str]:
    """Generates n_days deterministic weekday dates ending on a fixed reference trading day."""
    ref = end_date or date(2026, 12, 16)
    days: list[str] = []
    cur = ref
    while len(days) < n_days:
        if cur.weekday() < 5:
            days.append(cur.isoformat())
        cur -= timedelta(days=1)
    days.reverse()
    return days


def generate_historical_series(
    symbol: str,
    days: int = 60,
    scenario_id: str | None = None,
) -> list[dict[str, Any]]:
    """
    Produces a deterministic historical-replay OHLCV series for demo mode.
    Clearly tagged by callers as historical_replay / simulated_demo.
    """
    meta = INDIAN_STOCK_UNIVERSE.get(symbol.upper())
    if not meta:
        raise KeyError(f"Unknown symbol: {symbol}")

    dates = _trading_days(days)
    seed_val = sum(ord(c) * (idx + 1) for idx, c in enumerate(symbol.upper()))
    base_price = float(meta["base_price"])
    base_vol = int(meta["base_volume"])
    drift = float(meta["daily_drift"])
    vol_scale = float(meta["daily_vol"])

    # Walk backwards/forwards deterministically using smooth deterministic pseudo-noise
    price = base_price * 0.96
    series: list[dict[str, Any]] = []
    for i, d_str in enumerate(dates):
        wave1 = math.sin((i + 1) * 0.43 + seed_val * 0.07)
        wave2 = math.cos((i + 1) * 0.91 + seed_val * 0.13)
        daily_ret = drift + vol_scale * (0.65 * wave1 + 0.35 * wave2)
        vol_factor = 0.85 + 0.30 * abs(math.sin((i + 3) * 0.57 + seed_val * 0.11))

        # Apply subtle historical event on the final session if active scenario targets this symbol
        active_override = None
        if i == len(dates) - 1:
            if scenario_id and scenario_id in DEMO_SCENARIOS:
                sc = DEMO_SCENARIOS[scenario_id]
                if sc["symbol"] == symbol.upper():
                    active_override = sc["anomaly_override"]
            elif symbol.upper() == "HDFCBANK":
                # Default Watchtower demo highlight on HDFCBANK so initial scan finds a clear anomaly
                active_override = DEMO_SCENARIOS["hdfcbank_nim_volume_shock"]["anomaly_override"]

        if active_override:
            daily_ret = float(active_override["return_pct"])
            vol_factor = float(active_override["volume_multiplier"])
            intraday_span = float(active_override["intraday_range_pct"])
        else:
            intraday_span = max(0.008, abs(daily_ret) * 1.35 + 0.007)

        prev_close = price
        close_p = round(prev_close * (1.0 + daily_ret), 2)
        open_p = round(prev_close * (1.0 + daily_ret * 0.2), 2)
        high_p = round(max(open_p, close_p) * (1.0 + intraday_span * 0.45), 2)
        low_p = round(min(open_p, close_p) * (1.0 - intraday_span * 0.45), 2)
        volume = int(round(base_vol * vol_factor))

        series.append(
            {
                "date": d_str,
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "close": close_p,
                "volume": volume,
            }
        )
        price = close_p

    return series


def generate_index_series(index_symbol: str, days: int = 60) -> list[dict[str, Any]]:
    config = {
        "NIFTY50": {"base": 24180.0, "drift": 0.00035, "vol": 0.0075, "volume": 285_000_000},
        "SENSEX": {"base": 79850.0, "drift": 0.00035, "vol": 0.0074, "volume": 12_400_000},
    }[index_symbol]
    dates = _trading_days(days)
    seed_val = 101 if index_symbol == "NIFTY50" else 202
    price = config["base"] * 0.97
    out: list[dict[str, Any]] = []
    for i, d_str in enumerate(dates):
        ret = config["drift"] + config["vol"] * math.sin((i + 1) * 0.37 + seed_val)
        prev = price
        close_p = round(prev * (1.0 + ret), 2)
        open_p = round(prev * (1.0 + ret * 0.25), 2)
        high_p = round(max(open_p, close_p) * 1.004, 2)
        low_p = round(min(open_p, close_p) * 0.996, 2)
        out.append(
            {
                "date": d_str,
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "close": close_p,
                "volume": int(config["volume"] * (0.9 + 0.2 * abs(math.cos(i * 0.5)))),
            }
        )
        price = close_p
    return out
