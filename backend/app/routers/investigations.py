from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.agents.orchestrator import run_investigation
from app.auth import get_current_user_optional
from app.data.historical_scenarios import INDIAN_STOCK_UNIVERSE
from app.db import get_db
from app.models.schemas import InvestigationRecord, UserProfile

router = APIRouter(prefix="/api/investigations", tags=["AI Market Investigations"])


class ManualInvestigationRequest(BaseModel):
    symbol: str
    scenario_id: Optional[str] = None


@router.get("", response_model=list[InvestigationRecord])
def list_investigations(
    limit: int = 30,
    user: UserProfile = Depends(get_current_user_optional),
):
    return get_db().list_investigations(user_id=user.id, limit=limit)


@router.get("/{investigation_id}", response_model=InvestigationRecord)
def get_investigation(investigation_id: str):
    rec = get_db().get_investigation(investigation_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    return rec


@router.post("/run", response_model=InvestigationRecord)
def trigger_manual_investigation(
    req: ManualInvestigationRequest,
    user: UserProfile = Depends(get_current_user_optional),
):
    sym = req.symbol.upper().strip()
    if sym not in INDIAN_STOCK_UNIVERSE:
        raise HTTPException(status_code=404, detail=f"Unsupported symbol '{sym}'.")
    return run_investigation(
        symbol=sym,
        trigger_type="demo_scenario" if req.scenario_id else "manual",
        scenario_id=req.scenario_id,
        user_id=user.id,
    )
