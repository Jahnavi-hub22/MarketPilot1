import type {
  AnomalyAlert,
  AssistantResponse,
  CompanyProfile,
  CyberIncident,
  DemoScenario,
  EconomicIndicator,
  InvestigationRecord,
  MarketOverviewResponse,
  NewsItem,
  OHLCVPoint,
  PlatformStatus,
  PortfolioAnalytics,
  ProvenanceMeta,
  StockSnapshot,
  ThresholdConfig,
  UserProfile,
  WatchlistItem,
} from '../types'

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'
const TOKEN_KEY = 'marketpilot_access_token'

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try {
      const errBody = await res.json()
      if (errBody?.detail) {
        msg = typeof errBody.detail === 'string' ? errBody.detail : JSON.stringify(errBody.detail)
      }
    } catch {
      // ignore JSON parse failure
    }
    throw new Error(msg)
  }
  return (await res.json()) as T
}

export const api = {
  // Auth
  me: () => request<UserProfile>('/auth/me'),
  login: (email: string, password: string) =>
    request<{ access_token: string; user: UserProfile }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  register: (payload: { email: string; password: string; full_name: string; role: string }) =>
    request<{ access_token: string; user: UserProfile }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  // Market
  getOverview: (scenarioId?: string) =>
    request<MarketOverviewResponse>(
      `/market/overview${scenarioId ? `?scenario_id=${encodeURIComponent(scenarioId)}` : ''}`
    ),
  getIndexHistory: (indexKey: string, days = 45) =>
    request<{ index: string; series: OHLCVPoint[]; provenance: ProvenanceMeta }>(
      `/market/indices/${indexKey}/history?days=${days}`
    ),
  getStockHistory: (symbol: string, days = 60, scenarioId?: string) =>
    request<{ snapshot: StockSnapshot; series: OHLCVPoint[]; provenance: ProvenanceMeta }>(
      `/market/stocks/${symbol}/history?days=${days}${scenarioId ? `&scenario_id=${encodeURIComponent(scenarioId)}` : ''}`
    ),
  getScenarios: () => request<DemoScenario[]>('/market/scenarios'),

  // Watchtower
  runScan: (scenarioId?: string) =>
    request<{
      scanned_count: number
      anomalies_detected: number
      investigations_triggered: number
      scanned_symbols: Array<{
        symbol: string
        company_name: string
        price: number
        change_pct: number
        volume_ratio: number
        volume_z_score: number
        price_return_z_score: number
        volatility_ratio: number
        isolation_forest_flagged: boolean
        is_anomaly: boolean
        severity: string
      }>
      alerts: AnomalyAlert[]
      investigations: InvestigationRecord[]
      timestamp: string
    }>(`/watchtower/scan${scenarioId ? `?scenario_id=${encodeURIComponent(scenarioId)}` : ''}`, {
      method: 'POST',
    }),
  launchDemoScenario: (scenarioId: string) =>
    request<{
      scenario: DemoScenario
      scanned_count: number
      anomalies_detected: number
      investigations_triggered: number
      alerts: AnomalyAlert[]
      investigations: InvestigationRecord[]
    }>(`/watchtower/demo-scenario/${encodeURIComponent(scenarioId)}`, { method: 'POST' }),
  getAlerts: () => request<AnomalyAlert[]>('/watchtower/alerts'),
  updateAlertStatus: (alertId: string, status: AnomalyAlert['status']) =>
    request<{ id: string; status: string }>(`/watchtower/alerts/${alertId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
  getThresholds: () => request<ThresholdConfig>('/watchtower/thresholds'),
  updateThresholds: (cfg: ThresholdConfig) =>
    request<ThresholdConfig>('/watchtower/thresholds', {
      method: 'PUT',
      body: JSON.stringify(cfg),
    }),

  // Investigations
  getInvestigations: () => request<InvestigationRecord[]>('/investigations'),
  getInvestigation: (id: string) => request<InvestigationRecord>(`/investigations/${id}`),
  runManualInvestigation: (symbol: string, scenarioId?: string) =>
    request<InvestigationRecord>('/investigations/run', {
      method: 'POST',
      body: JSON.stringify({ symbol, scenario_id: scenarioId || null }),
    }),

  // Domain Intelligence
  getNews: (symbol?: string, category?: string) => {
    const params = new URLSearchParams()
    if (symbol) params.set('symbol', symbol)
    if (category && category !== 'all') params.set('category', category)
    const qs = params.toString()
    return request<NewsItem[]>(`/intelligence/news${qs ? `?${qs}` : ''}`)
  },
  getEconomic: (symbol?: string) =>
    request<EconomicIndicator[]>(`/intelligence/economic${symbol ? `?symbol=${encodeURIComponent(symbol)}` : ''}`),
  getCyber: (symbol?: string, category?: string) => {
    const params = new URLSearchParams()
    if (symbol) params.set('symbol', symbol)
    if (category && category !== 'all') params.set('category', category)
    const qs = params.toString()
    return request<CyberIncident[]>(`/intelligence/cyber${qs ? `?${qs}` : ''}`)
  },
  getBusinessProfiles: () => request<CompanyProfile[]>('/intelligence/business'),
  getBusinessProfile: (symbol: string) => request<CompanyProfile>(`/intelligence/business/${symbol}`),

  // Assistant
  askAssistant: (payload: {
    question: string
    symbol?: string
    investigation_id?: string
    beginner_friendly?: boolean
  }) =>
    request<AssistantResponse>('/assistant/query', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  // Portfolio
  getPortfolio: () => request<PortfolioAnalytics>('/portfolio'),
  upsertHolding: (payload: { symbol: string; quantity: number; average_buy_price: number; notes?: string }) =>
    request<PortfolioAnalytics>('/portfolio/holdings', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deleteHolding: (symbol: string) =>
    request<PortfolioAnalytics>(`/portfolio/holdings/${encodeURIComponent(symbol)}`, { method: 'DELETE' }),

  // Watchlists
  getWatchlists: () => request<WatchlistItem[]>('/watchlists'),
  upsertWatchlist: (payload: {
    symbol: string
    volume_z_threshold: number
    price_z_threshold: number
    volatility_ratio_threshold: number
    auto_investigate: boolean
  }) =>
    request<WatchlistItem>('/watchlists', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deleteWatchlist: (symbol: string) =>
    request<{ removed: string }>(`/watchlists/${encodeURIComponent(symbol)}`, { method: 'DELETE' }),

  // Settings
  getPlatformStatus: () => request<PlatformStatus>('/settings/status'),
  setDataMode: (data_mode: 'demo' | 'live') =>
    request<{ active_data_mode: 'demo' | 'live' }>('/settings/data-mode', {
      method: 'PUT',
      body: JSON.stringify({ data_mode }),
    }),
}
