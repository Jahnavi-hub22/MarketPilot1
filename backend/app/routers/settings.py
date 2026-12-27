from __future__ import annotations

from typing import Literal
from fastapi import APIRouter
from pydantic import BaseModel

from app.agents.llm_client import get_llm_status
from app.config import get_active_data_mode, get_settings, set_active_data_mode

router = APIRouter(prefix="/api/settings", tags=["Platform Settings"])


class DataModeUpdate(BaseModel):
    data_mode: Literal["demo", "live"]


@router.get("/status")
def get_platform_status():
    s = get_settings()
    return {
        "app_name": s.app_name,
        "version": s.app_version,
        "active_data_mode": get_active_data_mode(),
        "llm": get_llm_status(),
        "database": {
            "supabase_configured": s.supabase_configured,
            "active_backend": "supabase_with_local_cache" if s.supabase_configured else "local_sqlite_fallback",
        },
        "providers": {
            "market_live_capable": "Yahoo Finance NSE/BSE (.NS / ^NSEI / ^BSESN)",
            "market_demo_fallback": "MarketPilot Historical Indian Market Replay Dataset",
            "news_live_capable": "Economic Times & RBI Public RSS",
            "cyber_sources": "CERT-In & SEBI Public Advisories + Corporate Filings",
        },
    }


@router.put("/data-mode")
def update_data_mode(payload: DataModeUpdate):
    set_active_data_mode(payload.data_mode)
    return {"active_data_mode": get_active_data_mode()}
