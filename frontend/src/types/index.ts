export type DataMode = 'live_delayed' | 'historical_replay' | 'simulated_demo'
export type Severity = 'low' | 'medium' | 'high' | 'critical'

export type NavTab =
  | 'overview'
  | 'watchtower'
  | 'investigations'
  | 'market'
  | 'news'
  | 'cyber'
  | 'business'
  | 'assistant'
  | 'portfolio'
  | 'watchlists'
  | 'settings'

export interface ProvenanceMeta {
  data_mode: DataMode
  data_source: string
  retrieved_at: string
  is_live: boolean
  disclaimer: string
}

export interface IndexQuote {
  symbol: string
  name: string
  exchange: string
  price: number
  change: number
  change_percent: number
  day_high: number
  day_low: number
  previous_close: number
  volume?: number | null
  provenance: ProvenanceMeta
}

export interface StockSnapshot {
  symbol: string
  nse_ticker: string
  bse_code: string
  company_name: string
  sector: string
  exchange: string
  price: number
  change: number
  change_percent: number
  volume: number
  avg_volume_20d: number
  volume_ratio: number
  day_high: number
  day_low: number
  market_cap_cr: number
  pe_ratio?: number | null
  week_52_high: number
  week_52_low: number
  volatility_20d_pct: number
  provenance: ProvenanceMeta
}

export interface OHLCVPoint {
  date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
  rolling_avg_volume_20?: number | null
  volume_z_score?: number | null
  return_pct?: number | null
  is_anomaly: boolean
}

export interface SectorPerformance {
  sector: string
  avg_change_pct: number
  total_volume: number
  advancers: number
  decliners: number
  top_mover: string
  top_mover_change_pct: number
  unusual_activity_count: number
}

export interface MarketOverviewResponse {
  indices: IndexQuote[]
  stocks: StockSnapshot[]
  sectors: SectorPerformance[]
  market_breadth: { advancers: number; decliners: number; total: number }
  market_status_note: string
  provenance: ProvenanceMeta
}

export interface AnomalyMetrics {
  latest_close: number
  previous_close: number
  price_change_pct: number
  latest_volume: number
  rolling_mean_volume_20d: number
  volume_ratio: number
  volume_z_score: number
  price_return_z_score: number
  volatility_5d_pct: number
  volatility_20d_pct: number
  volatility_ratio: number
  isolation_forest_score: number
  isolation_forest_flagged: boolean
  composite_anomaly_score: number
  baseline_window_days: number
}

export interface AnomalyAlert {
  id: string
  symbol: string
  company_name: string
  exchange: string
  sector: string
  severity: Severity
  anomaly_type: string
  title: string
  explanation: string
  metrics: AnomalyMetrics
  data_mode: DataMode
  data_source: string
  status: 'open' | 'investigating' | 'resolved' | 'dismissed'
  investigation_id?: string | null
  detected_at: string
}

export interface ThresholdConfig {
  volume_z_threshold: number
  price_z_threshold: number
  volatility_ratio_threshold: number
  auto_investigate: boolean
}

export interface EvidenceItem {
  id: string
  agent_name: string
  category: string
  claim_type: 'verified_fact' | 'statistical_observation' | 'inference' | 'hypothesis'
  summary: string
  source_name: string
  source_url?: string | null
  timestamp: string
  credibility: 'high' | 'medium' | 'low' | 'unverified'
  supports_explanation?: string | null
}

export interface AgentTrace {
  agent_name: string
  role: string
  status: 'completed' | 'partial' | 'skipped'
  duration_ms: number
  summary: string
  key_findings: string[]
  evidence_count: number
}

export interface InvestigationReport {
  what_happened: string
  why_flagged: string
  historical_behaviour: string
  relevant_developments: string[]
  verified_facts: string[]
  ai_hypotheses: string[]
  supporting_evidence: EvidenceItem[]
  alternative_explanations: string[]
  affected_companies_and_sectors: string[]
  conflicting_or_missing_info: string[]
  uncertainties: string[]
  beginner_summary: string
  responsible_ai_disclaimer: string
}

export interface InvestigationRecord {
  id: string
  alert_id?: string | null
  symbol: string
  company_name: string
  sector: string
  trigger_type: 'autonomous_anomaly' | 'manual' | 'demo_scenario'
  status: string
  confidence_level: 'low' | 'moderate' | 'high'
  data_mode: DataMode
  llm_mode: string
  report: InvestigationReport
  agent_traces: AgentTrace[]
  created_at: string
}

export interface DemoScenario {
  id: string
  symbol: string
  title: string
  event_date_reference: string
  summary: string
  documented_context: string[]
}

export interface NewsItem {
  id: string
  title: string
  summary: string
  source: string
  url: string
  published_at: string
  category: string
  sentiment: 'positive' | 'neutral' | 'negative' | 'mixed'
  sentiment_score: number
  related_symbols: string[]
  credibility_tier: 'official_filing' | 'tier1_financial_media' | 'public_advisory' | 'unverified_social'
  is_simulated_or_historical: boolean
}

export interface EconomicIndicator {
  id: string
  name: string
  value: string
  previous_value: string
  change_note: string
  source: string
  source_url: string
  as_of: string
  impact_summary: string
  affected_sectors: string[]
}

export interface CyberIncident {
  id: string
  title: string
  category: string
  severity: Severity
  verification_status: 'confirmed_public_disclosure' | 'official_advisory' | 'unverified_report'
  affected_entity: string
  related_symbols: string[]
  sector: string
  summary: string
  business_impact_analysis: string
  source_name: string
  source_url: string
  published_at: string
  credibility_notes: string
}

export interface CompanyProfile {
  symbol: string
  company_name: string
  exchange: string
  sector: string
  industry: string
  headquarters: string
  business_summary: string
  revenue_segments: string[]
  key_operational_risks: string[]
  recent_announcements: { date: string; title: string; summary: string; source: string }[]
  cyber_exposure_profile: string
  fundamentals: Record<string, string | number | null>
}

export interface WatchlistItem {
  id: string
  symbol: string
  company_name: string
  exchange: string
  sector: string
  volume_z_threshold: number
  price_z_threshold: number
  volatility_ratio_threshold: number
  auto_investigate: boolean
  created_at: string
}

export interface PortfolioHoldingView {
  id: string
  symbol: string
  company_name: string
  sector: string
  quantity: number
  average_buy_price: number
  current_price: number
  invested_value: number
  current_value: number
  unrealized_pnl: number
  unrealized_pnl_pct: number
  allocation_pct: number
  volatility_20d_pct: number
  notes: string
}

export interface PortfolioAnalytics {
  holdings: PortfolioHoldingView[]
  total_invested: number
  total_current_value: number
  total_pnl: number
  total_pnl_pct: number
  sector_exposure: { sector: string; value: number; weight_pct: number }[]
  concentration_hhi: number
  concentration_label: 'Diversified' | 'Moderate Concentration' | 'High Concentration'
  top_holding_weight_pct: number
  estimated_portfolio_volatility_pct: number
  historical_series: { date: string; portfolio_value: number }[]
  risk_notes: string[]
  disclaimer: string
  provenance: ProvenanceMeta
}

export interface AssistantResponse {
  answer: string
  sources_used: { title: string; source: string }[]
  grounded_symbols: string[]
  llm_mode: string
  disclaimer: string
  timestamp: string
}

export interface UserProfile {
  id: string
  email: string
  full_name: string
  role: string
  auth_mode: 'supabase' | 'local_demo'
  created_at: string
}

export interface PlatformStatus {
  app_name: string
  version: string
  active_data_mode: 'demo' | 'live'
  llm: { provider: string; model: string; configured: boolean; mode_label: string }
  database: { supabase_configured: boolean; active_backend: string }
  providers: Record<string, string>
}
