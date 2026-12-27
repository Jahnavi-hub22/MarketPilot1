from __future__ import annotations

import re
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator


DataMode = Literal["live_delayed", "historical_replay", "simulated_demo"]
DataFreshness = Literal["LIVE", "DELAYED", "HISTORICAL", "STALE"]
Severity = Literal["low", "medium", "high", "critical"]
UserRole = Literal["admin", "analyst", "viewer", "demo"]


class ProvenanceMeta(BaseModel):
    data_mode: DataMode
    freshness_status: DataFreshness = "HISTORICAL"
    data_source: str
    retrieved_at: str
    last_successful_refresh_at: Optional[str] = None
    is_live: bool = False
    disclaimer: str


class IndexQuote(BaseModel):
    symbol: str
    name: str
    exchange: str
    price: float
    change: float
    change_percent: float
    day_high: float
    day_low: float
    previous_close: float
    volume: Optional[int] = None
    provenance: ProvenanceMeta


class StockSnapshot(BaseModel):
    symbol: str
    nse_ticker: str
    bse_code: str
    company_name: str
    sector: str
    exchange: str = "NSE"
    price: float
    change: float
    change_percent: float
    volume: int
    avg_volume_20d: int
    volume_ratio: float
    day_high: float
    day_low: float
    market_cap_cr: float
    pe_ratio: Optional[float] = None
    week_52_high: float
    week_52_low: float
    volatility_20d_pct: float
    provenance: ProvenanceMeta


class OHLCVPoint(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    rolling_avg_volume_20: Optional[float] = None
    volume_z_score: Optional[float] = None
    return_pct: Optional[float] = None
    is_anomaly: bool = False


class SectorPerformance(BaseModel):
    sector: str
    avg_change_pct: float
    total_volume: int
    advancers: int
    decliners: int
    top_mover: str
    top_mover_change_pct: float
    unusual_activity_count: int = 0


class MarketOverviewResponse(BaseModel):
    indices: list[IndexQuote]
    stocks: list[StockSnapshot]
    sectors: list[SectorPerformance]
    market_breadth: dict[str, int]
    market_status_note: str
    provenance: ProvenanceMeta


class AnomalyMetrics(BaseModel):
    latest_close: float
    previous_close: float
    price_change_pct: float
    latest_volume: int
    rolling_mean_volume_20d: float
    volume_ratio: float
    volume_z_score: float
    price_return_z_score: float
    volatility_5d_pct: float
    volatility_20d_pct: float
    volatility_ratio: float
    isolation_forest_score: float
    isolation_forest_flagged: bool
    composite_anomaly_score: float
    baseline_window_days: int = 20


class AnomalyAlert(BaseModel):
    id: str
    symbol: str
    company_name: str
    exchange: str = "NSE"
    sector: str
    severity: Severity
    anomaly_type: str
    title: str
    explanation: str
    metrics: AnomalyMetrics
    data_mode: DataMode
    data_source: str
    is_demo: bool = False
    correlation_key: Optional[str] = None
    status: Literal["open", "investigating", "resolved", "dismissed"] = "open"
    investigation_id: Optional[str] = None
    detected_at: str


class ThresholdConfig(BaseModel):
    volume_z_threshold: float = Field(default=2.5, ge=1.0, le=6.0)
    price_z_threshold: float = Field(default=2.5, ge=1.0, le=6.0)
    volatility_ratio_threshold: float = Field(default=1.8, ge=1.1, le=5.0)
    auto_investigate: bool = True
    notify_news_alerts: bool = True


class EvidenceItem(BaseModel):
    id: str
    agent_name: str
    category: Literal["market", "news", "economic", "cybersecurity", "business", "statistical"]
    claim_type: Literal["verified_fact", "statistical_observation", "inference", "hypothesis"]
    summary: str
    source_name: str
    source_url: Optional[str] = None
    timestamp: str
    credibility: Literal["high", "medium", "low", "unverified"] = "high"
    supports_explanation: Optional[str] = None


class AgentTrace(BaseModel):
    agent_name: str
    role: str
    status: Literal["completed", "partial", "skipped"]
    duration_ms: int
    summary: str
    key_findings: list[str]
    evidence_count: int


class InvestigationReport(BaseModel):
    what_happened: str
    why_flagged: str
    historical_behaviour: str
    relevant_developments: list[str]
    verified_facts: list[str]
    ai_hypotheses: list[str]
    supporting_evidence: list[EvidenceItem]
    alternative_explanations: list[str]
    affected_companies_and_sectors: list[str]
    conflicting_or_missing_info: list[str]
    uncertainties: list[str]
    beginner_summary: str
    responsible_ai_disclaimer: str


class InvestigationRecord(BaseModel):
    id: str
    alert_id: Optional[str] = None
    symbol: str
    company_name: str
    sector: str
    trigger_type: Literal["autonomous_anomaly", "manual", "demo_scenario", "news_correlated"]
    status: str = "completed"
    confidence_level: Literal["low", "moderate", "high"]
    data_mode: DataMode
    llm_mode: str
    is_demo: bool = False
    report: InvestigationReport
    agent_traces: list[AgentTrace]
    created_at: str


NewsCategory = Literal[
    "earnings",
    "macro",
    "regulation",
    "cybersecurity",
    "corporate_action",
    "sector",
    "market",
]


class NewsItem(BaseModel):
    id: str
    article_hash: str = ""
    title: str
    summary: str
    source: str
    url: str
    published_at: str
    ingested_at: Optional[str] = None
    category: NewsCategory
    sentiment: Literal["positive", "neutral", "negative", "mixed"]
    sentiment_score: float
    related_companies: list[str] = []
    related_symbols: list[str] = []
    related_sectors: list[str] = []
    credibility_tier: Literal["official_filing", "tier1_financial_media", "public_advisory", "unverified_social"]
    verified_facts: list[str] = []
    market_implication_hypothesis: str = ""
    analysis_mode: str = "deterministic_nlp"
    freshness_status: DataFreshness = "HISTORICAL"
    is_simulated_or_historical: bool = False


class NewsSourceStatus(BaseModel):
    source_id: str
    source_name: str
    source_type: str
    url: str
    status: Literal["ok", "unavailable", "skipped_demo", "requires_key"]
    articles_fetched: int = 0
    last_attempt_at: Optional[str] = None
    last_success_at: Optional[str] = None
    error_message: Optional[str] = None


class NewsRefreshConfig(BaseModel):
    refresh_interval_seconds: int = Field(default=300, ge=30, le=3600)
    auto_refresh_enabled: bool = True


class NewsFeedResponse(BaseModel):
    articles: list[NewsItem]
    total_count: int
    freshness_status: DataFreshness
    data_mode: Literal["demo", "live"]
    last_successful_refresh_at: Optional[str] = None
    refresh_interval_seconds: int
    auto_refresh_enabled: bool
    sources_status: list[NewsSourceStatus]
    correlated_alerts_created: int = 0
    available_sources: list[str] = []


class EconomicIndicator(BaseModel):
    id: str
    name: str
    value: str
    previous_value: str
    change_note: str
    source: str
    source_url: str
    as_of: str
    last_updated_at: Optional[str] = None
    freshness_status: DataFreshness = "HISTORICAL"
    impact_summary: str
    affected_sectors: list[str]


class CyberIncident(BaseModel):
    id: str
    title: str
    category: Literal["corporate_breach", "financial_phishing", "investment_scam", "sector_advisory", "source_warning"]
    severity: Severity
    verification_status: Literal["confirmed_public_disclosure", "official_advisory", "unverified_report"]
    affected_entity: str
    related_symbols: list[str]
    sector: str
    summary: str
    business_impact_analysis: str
    source_name: str
    source_url: str
    published_at: str
    credibility_notes: str


class CompanyProfile(BaseModel):
    symbol: str
    company_name: str
    exchange: str
    sector: str
    industry: str
    headquarters: str
    business_summary: str
    revenue_segments: list[str]
    key_operational_risks: list[str]
    recent_announcements: list[dict[str, str]]
    cyber_exposure_profile: str
    fundamentals: dict[str, Any]


class WatchlistItem(BaseModel):
    id: str
    symbol: str
    company_name: str
    exchange: str = "NSE"
    sector: str
    volume_z_threshold: float = 2.5
    price_z_threshold: float = 2.5
    volatility_ratio_threshold: float = 1.8
    auto_investigate: bool = True
    created_at: str


class WatchlistCreate(BaseModel):
    symbol: str
    volume_z_threshold: float = Field(default=2.5, ge=1.0, le=6.0)
    price_z_threshold: float = Field(default=2.5, ge=1.0, le=6.0)
    volatility_ratio_threshold: float = Field(default=1.8, ge=1.1, le=5.0)
    auto_investigate: bool = True


class PortfolioHoldingInput(BaseModel):
    symbol: str
    quantity: float = Field(..., gt=0)
    average_buy_price: float = Field(..., gt=0)
    notes: str = ""


class PortfolioHoldingView(BaseModel):
    id: str
    symbol: str
    company_name: str
    sector: str
    quantity: float
    average_buy_price: float
    current_price: float
    invested_value: float
    current_value: float
    unrealized_pnl: float
    unrealized_pnl_pct: float
    allocation_pct: float
    volatility_20d_pct: float
    notes: str = ""


class PortfolioAnalytics(BaseModel):
    holdings: list[PortfolioHoldingView]
    total_invested: float
    total_current_value: float
    total_pnl: float
    total_pnl_pct: float
    sector_exposure: list[dict[str, Any]]
    concentration_hhi: float
    concentration_label: Literal["Diversified", "Moderate Concentration", "High Concentration"]
    top_holding_weight_pct: float
    estimated_portfolio_volatility_pct: float
    historical_series: list[dict[str, Any]]
    risk_notes: list[str]
    disclaimer: str
    provenance: ProvenanceMeta


class AssistantQuery(BaseModel):
    question: str = Field(..., min_length=2, max_length=1500)
    symbol: Optional[str] = None
    investigation_id: Optional[str] = None
    beginner_friendly: bool = True


class AssistantResponse(BaseModel):
    answer: str
    sources_used: list[dict[str, str]]
    grounded_symbols: list[str]
    llm_mode: str
    disclaimer: str
    timestamp: str


# --- Authentication, 2FA, RBAC & User Management Schemas ---

def validate_password_strength(password: str) -> str:
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must include at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must include at least one lowercase letter.")
    if not re.search(r"\d", password):
        raise ValueError("Password must include at least one digit.")
    if not re.search(r"[^A-Za-z0-9]", password):
        raise ValueError("Password must include at least one special character.")
    return password


class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    account_type: Literal["viewer", "analyst"] = "analyst"

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cleaned):
            raise ValueError("Please enter a valid email address.")
        return cleaned

    @field_validator("password")
    @classmethod
    def check_pw(cls, v: str) -> str:
        return validate_password_strength(v)

    @field_validator("confirm_password")
    @classmethod
    def check_match(cls, v: str, info) -> str:
        pw = info.data.get("password")
        if pw and v != pw:
            raise ValueError("Passwords do not match.")
        return v


class UserLogin(BaseModel):
    email: str
    password: str
    remember_me: bool = False


class TwoFactorLoginChallenge(BaseModel):
    challenge_token: str
    code: str = Field(..., min_length=6, max_length=20)
    remember_me: bool = False


class VerifyEmailRequest(BaseModel):
    token: str = Field(..., min_length=10)


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_pw(cls, v: str) -> str:
        return validate_password_strength(v)

    @field_validator("confirm_password")
    @classmethod
    def check_match(cls, v: str, info) -> str:
        pw = info.data.get("new_password")
        if pw and v != pw:
            raise ValueError("Passwords do not match.")
        return v


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_pw(cls, v: str) -> str:
        return validate_password_strength(v)

    @field_validator("confirm_password")
    @classmethod
    def check_match(cls, v: str, info) -> str:
        pw = info.data.get("new_password")
        if pw and v != pw:
            raise ValueError("Passwords do not match.")
        return v


class TwoFactorVerifySetupRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=10)


class TwoFactorDisableRequest(BaseModel):
    password: str
    code: str = Field(..., min_length=6, max_length=20)


class UserProfile(BaseModel):
    id: str
    email: str
    full_name: str
    role: UserRole
    is_demo: bool = False
    is_active: bool = True
    email_verified: bool = False
    totp_enabled: bool = False
    dashboard_preferences: dict[str, Any] = {}
    auth_mode: Literal["supabase", "local_secure", "demo_sandbox"]
    created_at: str


class AuthTokenResponse(BaseModel):
    access_token: Optional[str] = None
    token_type: str = "bearer"
    expires_at: Optional[str] = None
    requires_2fa: bool = False
    challenge_token: Optional[str] = None
    email_verification_required: bool = False
    dev_verification_token: Optional[str] = None
    message: Optional[str] = None
    user: Optional[UserProfile] = None


class UserSessionView(BaseModel):
    id: str
    remember_me: bool
    ip_address: str
    user_agent: str
    created_at: str
    expires_at: str
    is_current: bool = False


class AuditLogEntry(BaseModel):
    id: str
    actor_user_id: Optional[str] = None
    actor_email: Optional[str] = None
    event_type: str
    target_resource: Optional[str] = None
    outcome: str
    ip_address: Optional[str] = None
    details: dict[str, Any] = {}
    created_at: str


class AdminRoleUpdate(BaseModel):
    role: Literal["admin", "analyst", "viewer"]


class AdminStatusUpdate(BaseModel):
    is_active: bool
