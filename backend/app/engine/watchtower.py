from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
import uuid

from app.data.historical_scenarios import DEMO_SCENARIOS, INDIAN_STOCK_UNIVERSE
from app.db import get_db
from app.engine.anomaly_detector import compute_anomaly_metrics, evaluate_thresholds
from app.models.schemas import AnomalyAlert, InvestigationRecord, ThresholdConfig
from app.providers.market_provider import get_stock_ohlcv


def run_watchtower_scan(
    user_id: str,
    scenario_id: Optional[str] = None,
    override_thresholds: Optional[ThresholdConfig] = None,
    auto_investigate: Optional[bool] = None,
) -> dict:
    """
    Runs a full Autonomous Market Watchtower cycle:
      1. Loads user's watchlist & per-symbol thresholds
      2. Retrieves OHLCV time series from configured provider (or Historical Demo Scenario)
      3. Executes statistical & IsolationForest anomaly detection
      4. Persists alerts and automatically triggers the 7-Agent Investigation Orchestrator
    """
    from app.agents.orchestrator import run_investigation

    db = get_db()
    watchlist = db.list_watchlist(user_id)
    prefs = db.get_preferences(user_id)

    # Ensure scenario target symbol is scanned even if user removed it from watchlist
    symbols_to_scan = list(watchlist)
    if scenario_id and scenario_id in DEMO_SCENARIOS:
        target_sym = DEMO_SCENARIOS[scenario_id]["symbol"]
        if not any(w["symbol"] == target_sym for w in symbols_to_scan):
            meta = INDIAN_STOCK_UNIVERSE[target_sym]
            symbols_to_scan.insert(
                0,
                {
                    "symbol": target_sym,
                    "company_name": meta["company_name"],
                    "exchange": "NSE",
                    "sector": meta["sector"],
                    "volume_z_threshold": prefs["volume_z_threshold"],
                    "price_z_threshold": prefs["price_z_threshold"],
                    "volatility_ratio_threshold": prefs["volatility_ratio_threshold"],
                    "auto_investigate": True,
                },
            )

    alerts_created: list[AnomalyAlert] = []
    investigations_created: list[InvestigationRecord] = []
    scanned_summaries: list[dict] = []

    for item in symbols_to_scan:
        sym = item["symbol"]
        if sym not in INDIAN_STOCK_UNIVERSE:
            continue
        meta = INDIAN_STOCK_UNIVERSE[sym]
        th = override_thresholds or ThresholdConfig(
            volume_z_threshold=float(item.get("volume_z_threshold", prefs["volume_z_threshold"])),
            price_z_threshold=float(item.get("price_z_threshold", prefs["price_z_threshold"])),
            volatility_ratio_threshold=float(item.get("volatility_ratio_threshold", prefs["volatility_ratio_threshold"])),
            auto_investigate=bool(item.get("auto_investigate", prefs["auto_investigate"])),
        )

        rows, prov = get_stock_ohlcv(sym, days=60, scenario_id=scenario_id)
        metrics = compute_anomaly_metrics(rows)
        is_anom, anom_type, severity, explanation = evaluate_thresholds(metrics, th)

        scanned_summaries.append(
            {
                "symbol": sym,
                "company_name": meta["company_name"],
                "price": metrics.latest_close,
                "change_pct": metrics.price_change_pct,
                "volume_ratio": metrics.volume_ratio,
                "volume_z_score": metrics.volume_z_score,
                "price_return_z_score": metrics.price_return_z_score,
                "volatility_ratio": metrics.volatility_ratio,
                "isolation_forest_flagged": metrics.isolation_forest_flagged,
                "is_anomaly": is_anom,
                "severity": severity if is_anom else "normal",
            }
        )

        if is_anom and anom_type:
            alert_id = str(uuid.uuid4())
            alert = AnomalyAlert(
                id=alert_id,
                symbol=sym,
                company_name=meta["company_name"],
                exchange="NSE",
                sector=meta["sector"],
                severity=severity,
                anomaly_type=anom_type,
                title=f"{sym}: {anom_type} ({metrics.volume_ratio:.1f}x Vol, {metrics.price_change_pct:+.2f}%)",
                explanation=explanation,
                metrics=metrics,
                data_mode=prov.data_mode,
                data_source=prov.data_source,
                status="open",
                detected_at=datetime.now(timezone.utc).isoformat(),
            )
            db.save_alert(alert.model_dump(), user_id=user_id)

            should_inv = th.auto_investigate if auto_investigate is None else auto_investigate
            if should_inv:
                trig = "demo_scenario" if scenario_id else "autonomous_anomaly"
                inv = run_investigation(
                    symbol=sym,
                    trigger_type=trig,
                    alert=alert,
                    scenario_id=scenario_id,
                    user_id=user_id,
                )
                alert.investigation_id = inv.id
                alert.status = "investigating"
                db.update_alert_investigation(alert.id, inv.id, "investigating")
                investigations_created.append(inv)

            alerts_created.append(alert)

    return {
        "scanned_count": len(scanned_summaries),
        "anomalies_detected": len(alerts_created),
        "investigations_triggered": len(investigations_created),
        "scanned_symbols": scanned_summaries,
        "alerts": [a.model_dump() for a in alerts_created],
        "investigations": [i.model_dump() for i in investigations_created],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
