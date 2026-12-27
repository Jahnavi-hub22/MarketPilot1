from __future__ import annotations

from typing import Any, Optional, TypedDict


class InvestigationState(TypedDict, total=False):
    symbol: str
    company_name: str
    sector: str
    trigger_type: str
    scenario_id: Optional[str]
    alert: Optional[dict[str, Any]]
    ohlcv_rows: list[dict[str, Any]]
    data_mode: str
    data_source: str

    # Agent outputs
    anomaly_metrics: dict[str, Any]
    market_findings: dict[str, Any]
    news_findings: dict[str, Any]
    economic_findings: dict[str, Any]
    cyber_findings: dict[str, Any]
    business_findings: dict[str, Any]

    # Accumulated trace & evidence
    evidence_items: list[dict[str, Any]]
    agent_traces: list[dict[str, Any]]

    # Final Chief Orchestrator synthesis
    confidence_level: str
    llm_mode: str
    report: dict[str, Any]
