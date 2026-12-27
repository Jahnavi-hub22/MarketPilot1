from __future__ import annotations

from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth import get_current_user_optional
from app.data.historical_scenarios import DEMO_SCENARIOS
from app.db import get_db
from app.engine.watchtower import run_watchtower_scan
from app.models.schemas import ThresholdConfig, UserProfile

router = APIRouter(prefix="/api/watchtower", tags=["Autonomous Watchtower"])


class AlertStatusPatch(BaseModel):
    status: Literal["open", "investigating", "resolved", "dismissed"]


@router.post("/scan")
def trigger_scan(
    scenario_id: Optional[str] = None,
    auto_investigate: Optional[bool] = None,
    user: UserProfile = Depends(get_current_user_optional),
):
    if scenario_id and scenario_id not in DEMO_SCENARIOS:
        raise HTTPException(status_code=404, detail=f"Unknown scenario_id '{scenario_id}'.")
    return run_watchtower_scan(
        user_id=user.id,
        scenario_id=scenario_id,
        auto_investigate=auto_investigate,
    )


@router.post("/demo-scenario/{scenario_id}")
def launch_demo_scenario(
    scenario_id: str,
    user: UserProfile = Depends(get_current_user_optional),
):
    if scenario_id not in DEMO_SCENARIOS:
        raise HTTPException(status_code=404, detail=f"Unknown demo scenario '{scenario_id}'.")
    result = run_watchtower_scan(
        user_id=user.id,
        scenario_id=scenario_id,
        auto_investigate=True,
    )
    return {"scenario": DEMO_SCENARIOS[scenario_id], **result}


@router.get("/alerts")
def get_alerts(
    limit: int = 40,
    user: UserProfile = Depends(get_current_user_optional),
):
    return get_db().list_alerts(user_id=user.id, limit=limit)


@router.patch("/alerts/{alert_id}/status")
def update_alert_status(alert_id: str, body: AlertStatusPatch):
    ok = get_db().update_alert_status(alert_id, body.status)
    if not ok:
        raise HTTPException(status_code=404, detail="Alert not found.")
    return {"id": alert_id, "status": body.status}


@router.get("/thresholds", response_model=ThresholdConfig)
def get_thresholds(user: UserProfile = Depends(get_current_user_optional)):
    prefs = get_db().get_preferences(user.id)
    return ThresholdConfig(**prefs)


@router.put("/thresholds", response_model=ThresholdConfig)
def update_thresholds(
    config: ThresholdConfig,
    user: UserProfile = Depends(get_current_user_optional),
):
    saved = get_db().save_preferences(user.id, config.model_dump())
    return ThresholdConfig(**saved)
