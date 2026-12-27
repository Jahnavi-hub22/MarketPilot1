from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db import get_db
from app.routers import (
    assistant,
    auth,
    intelligence,
    investigations,
    market,
    portfolio,
    settings as settings_router,
    watchlists,
    watchtower,
)

settings = get_settings()

app = FastAPI(
    title="MarketPilot API",
    description="Autonomous Multi-Agent AI Market Intelligence & Investigation Platform for Indian Financial Markets (NSE & BSE).",
    version=settings.app_version,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on import/startup
get_db()

app.include_router(auth.router)
app.include_router(market.router)
app.include_router(watchtower.router)
app.include_router(investigations.router)
app.include_router(intelligence.router)
app.include_router(assistant.router)
app.include_router(portfolio.router)
app.include_router(watchlists.router)
app.include_router(settings_router.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "marketpilot-backend", "version": settings.app_version}
