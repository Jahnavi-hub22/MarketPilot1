import { useEffect, useState } from 'react'
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  FileSearch,
  Play,
  Radar,
  TrendingUp,
} from 'lucide-react'
import { api } from '../api/client'
import { AlertCard } from '../components/AlertCard'
import { IndexSparkChart, SectorPerformanceBarChart } from '../components/Charts'
import { ProvenanceBadge } from '../components/ProvenanceBadge'
import { useApp } from '../context/AppContext'
import type {
  AnomalyAlert,
  DemoScenario,
  InvestigationRecord,
  MarketOverviewResponse,
  OHLCVPoint,
} from '../types'

export function OverviewPage() {
  const {
    activeScenarioId,
    setActiveScenarioId,
    setActiveTab,
    setSelectedSymbol,
    setSelectedInvestigationId,
    pushToast,
    refreshCounter,
    triggerGlobalRefresh,
  } = useApp()

  const [overview, setOverview] = useState<MarketOverviewResponse | null>(null)
  const [niftyHist, setNiftyHist] = useState<OHLCVPoint[]>([])
  const [sensexHist, setSensexHist] = useState<OHLCVPoint[]>([])
  const [alerts, setAlerts] = useState<AnomalyAlert[]>([])
  const [investigations, setInvestigations] = useState<InvestigationRecord[]>([])
  const [scenarios, setScenarios] = useState<DemoScenario[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [launchingId, setLaunchingId] = useState<string | null>(null)

  useEffect(() => {
    let mounted = true
    setLoading(true)
    setError(null)
    Promise.all([
      api.getOverview(activeScenarioId),
      api.getIndexHistory('NIFTY50', 30),
      api.getIndexHistory('SENSEX', 30),
      api.getAlerts(),
      api.getInvestigations(),
      api.getScenarios(),
    ])
      .then(([ov, nh, sh, al, inv, sc]) => {
        if (!mounted) return
        setOverview(ov)
        setNiftyHist(nh.series)
        setSensexHist(sh.series)
        setAlerts(al)
        setInvestigations(inv)
        setScenarios(sc)
      })
      .catch((err) => {
        if (mounted) setError(err instanceof Error ? err.message : 'Failed to load market overview')
      })
      .finally(() => {
        if (mounted) setLoading(false)
      })
    return () => {
      mounted = false
    }
  }, [activeScenarioId, refreshCounter])

  const handleLaunchScenario = async (scenarioId: string) => {
    setLaunchingId(scenarioId)
    try {
      setActiveScenarioId(scenarioId)
      const res = await api.launchDemoScenario(scenarioId)
      pushToast({
        type: 'success',
        title: `Scenario Completed: ${res.anomalies_detected} anomaly, ${res.investigations_triggered} investigation`,
        detail: res.scenario.title,
      })
      triggerGlobalRefresh()
      if (res.investigations?.[0]) {
        setSelectedInvestigationId(res.investigations[0].id)
      }
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Scenario launch failed',
        detail: err instanceof Error ? err.message : 'Unknown error',
      })
    } finally {
      setLaunchingId(null)
    }
  }

  if (loading && !overview) {
    return (
      <div className="space-y-4">
        <div className="h-20 animate-pulse rounded-2xl bg-slate-900/70" />
        <div className="grid gap-4 md:grid-cols-2">
          <div className="h-44 animate-pulse rounded-2xl bg-slate-900/70" />
          <div className="h-44 animate-pulse rounded-2xl bg-slate-900/70" />
        </div>
        <div className="h-72 animate-pulse rounded-2xl bg-slate-900/70" />
      </div>
    )
  }

  if (error) {
    return (
      <div className="rounded-2xl border border-rose-500/40 bg-rose-500/10 p-6 text-sm text-rose-200">
        Failed to load dashboard: {error}
      </div>
    )
  }

  if (!overview) return null

  return (
    <div className="space-y-6">
      {/* Header & Provenance Banner */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800/80 bg-[#0B1221] p-4">
        <div>
          <h1 className="text-lg font-bold text-white">Indian Market Intelligence Overview</h1>
          <p className="mt-0.5 text-xs text-slate-400">{overview.market_status_note}</p>
        </div>
        <ProvenanceBadge provenance={overview.provenance} />
      </div>

      {/* Benchmark Indices + Breadth */}
      <div className="grid gap-4 lg:grid-cols-3">
        {overview.indices.map((idx) => {
          const pos = idx.change >= 0
          const chartData = idx.name.includes('NIFTY') ? niftyHist : sensexHist
          return (
            <div
              key={idx.symbol}
              className="rounded-2xl border border-slate-800/90 bg-[#0B1221] p-4 transition hover:border-slate-700"
            >
              <div className="flex items-start justify-between">
                <div>
                  <span className="text-xs font-semibold tracking-wider text-slate-400">
                    {idx.exchange} · {idx.symbol}
                  </span>
                  <h3 className="text-base font-bold text-white">{idx.name}</h3>
                </div>
                <span
                  className={`inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold font-mono-num ${
                    pos ? 'bg-emerald-500/15 text-emerald-400' : 'bg-rose-500/15 text-rose-400'
                  }`}
                >
                  {pos ? <ArrowUpRight className="h-3.5 w-3.5" /> : <ArrowDownRight className="h-3.5 w-3.5" />}
                  {pos ? '+' : ''}
                  {idx.change_percent.toFixed(2)}%
                </span>
              </div>
              <div className="mt-2 flex items-baseline gap-3">
                <span className="font-mono-num text-2xl font-bold text-white">
                  {idx.price.toLocaleString('en-IN')}
                </span>
                <span className={`font-mono-num text-xs ${pos ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {pos ? '+' : ''}
                  {idx.change.toFixed(2)}
                </span>
              </div>
              <div className="mt-2">
                <IndexSparkChart data={chartData} positive={pos} />
              </div>
              <div className="mt-2 flex justify-between text-[11px] text-slate-500 font-mono-num">
                <span>Low: {idx.day_low.toLocaleString('en-IN')}</span>
                <span>High: {idx.day_high.toLocaleString('en-IN')}</span>
              </div>
            </div>
          )
        })}

        {/* Market Breadth & Watchtower Status Card */}
        <div className="flex flex-col justify-between rounded-2xl border border-slate-800/90 bg-[#0B1221] p-4">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                Watchtower Telemetry
              </span>
              <Radar className="h-4 w-4 text-cyan-400" />
            </div>
            <div className="mt-3 grid grid-cols-2 gap-3">
              <div className="rounded-xl border border-slate-800 bg-[#070C17] p-3">
                <div className="text-[11px] text-slate-400">Active Alerts</div>
                <div className="mt-1 font-mono-num text-2xl font-bold text-amber-300">{alerts.length}</div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#070C17] p-3">
                <div className="text-[11px] text-slate-400">Investigations</div>
                <div className="mt-1 font-mono-num text-2xl font-bold text-cyan-300">
                  {investigations.length}
                </div>
              </div>
            </div>
            <div className="mt-3">
              <div className="mb-1 flex justify-between text-xs text-slate-400">
                <span>Universe Breadth</span>
                <span className="font-mono-num">
                  {overview.market_breadth.advancers} Adv / {overview.market_breadth.decliners} Dec
                </span>
              </div>
              <div className="flex h-2 overflow-hidden rounded-full bg-slate-800">
                <div
                  className="bg-emerald-500"
                  style={{
                    width: `${(overview.market_breadth.advancers / Math.max(overview.market_breadth.total, 1)) * 100}%`,
                  }}
                />
                <div
                  className="bg-rose-500"
                  style={{
                    width: `${(overview.market_breadth.decliners / Math.max(overview.market_breadth.total, 1)) * 100}%`,
                  }}
                />
              </div>
            </div>
          </div>

          <div className="mt-4 flex gap-2">
            <button
              onClick={() => setActiveTab('watchtower')}
              className="flex-1 rounded-xl border border-cyan-500/30 bg-cyan-500/10 py-2 text-xs font-semibold text-cyan-300 hover:bg-cyan-500/20"
            >
              Open Watchtower
            </button>
            <button
              onClick={() => setActiveTab('investigations')}
              className="flex-1 rounded-xl border border-slate-700 bg-slate-800/60 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-800"
            >
              Investigations
            </button>
          </div>
        </div>
      </div>

      {/* Documented Historical Demo Scenarios */}
      <div className="rounded-2xl border border-slate-800/90 bg-[#0B1221] p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-white">
              Hackathon Demo Scenarios (Documented Historical Replay)
            </h2>
            <p className="text-xs text-slate-400">
              Trigger an end-to-end statistical anomaly detection → 7-agent LangGraph investigation workflow.
            </p>
          </div>
          {activeScenarioId && (
            <button
              onClick={() => setActiveScenarioId(undefined)}
              className="rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-slate-300 hover:bg-slate-800"
            >
              Reset Scenario Filter
            </button>
          )}
        </div>
        <div className="grid gap-3 md:grid-cols-3">
          {scenarios.map((sc) => (
            <div
              key={sc.id}
              className={`flex flex-col justify-between rounded-xl border p-3.5 transition ${
                activeScenarioId === sc.id
                  ? 'border-cyan-500/60 bg-cyan-500/5'
                  : 'border-slate-800 bg-[#070C17]'
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded bg-violet-500/15 px-2 py-0.5 font-mono-num text-[11px] font-semibold text-violet-300">
                    {sc.symbol}
                  </span>
                  <span className="text-[10px] text-amber-300">HISTORICAL REPLAY</span>
                </div>
                <h3 className="mt-2 text-xs font-semibold text-slate-100">{sc.title}</h3>
                <p className="mt-1 text-[11px] leading-relaxed text-slate-400">{sc.summary}</p>
              </div>
              <button
                onClick={() => handleLaunchScenario(sc.id)}
                disabled={launchingId !== null}
                className="mt-3 inline-flex items-center justify-center gap-1.5 rounded-lg bg-blue-600/20 py-2 text-xs font-semibold text-blue-300 ring-1 ring-blue-500/30 transition hover:bg-blue-600/30 disabled:opacity-50"
              >
                <Play className="h-3.5 w-3.5" />
                {launchingId === sc.id ? 'Detecting & Investigating...' : 'Launch Scenario'}
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Stocks Watchlist Grid & Sector Performance */}
      <div className="grid gap-6 xl:grid-cols-3">
        <div className="rounded-2xl border border-slate-800/90 bg-[#0B1221] p-4 xl:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
              <TrendingUp className="h-4 w-4 text-cyan-400" />
              Tracked NSE / BSE Equities
            </h2>
            <span className="text-[11px] text-slate-400">Click a stock for chart & deep dive</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="pb-2.5 font-medium">Symbol</th>
                  <th className="pb-2.5 font-medium">Sector</th>
                  <th className="pb-2.5 text-right font-medium">Price (₹)</th>
                  <th className="pb-2.5 text-right font-medium">Change</th>
                  <th className="pb-2.5 text-right font-medium">Volume Ratio</th>
                  <th className="pb-2.5 text-right font-medium">20D Vol</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {overview.stocks.map((s) => {
                  const pos = s.change_percent >= 0
                  return (
                    <tr
                      key={s.symbol}
                      onClick={() => {
                        setSelectedSymbol(s.symbol)
                        setActiveTab('market')
                      }}
                      className="cursor-pointer transition hover:bg-slate-800/40"
                    >
                      <td className="py-2.5">
                        <div className="font-semibold text-white">{s.symbol}</div>
                        <div className="text-[11px] text-slate-500">{s.company_name}</div>
                      </td>
                      <td className="py-2.5 text-slate-400">{s.sector}</td>
                      <td className="py-2.5 text-right font-mono-num font-semibold text-slate-100">
                        ₹{s.price.toLocaleString('en-IN')}
                      </td>
                      <td
                        className={`py-2.5 text-right font-mono-num font-semibold ${
                          pos ? 'text-emerald-400' : 'text-rose-400'
                        }`}
                      >
                        {pos ? '+' : ''}
                        {s.change_percent.toFixed(2)}%
                      </td>
                      <td className="py-2.5 text-right font-mono-num">
                        <span
                          className={`rounded px-1.5 py-0.5 ${
                            s.volume_ratio >= 2.2
                              ? 'bg-amber-500/20 text-amber-300'
                              : 'text-slate-300'
                          }`}
                        >
                          {s.volume_ratio.toFixed(2)}x
                        </span>
                      </td>
                      <td className="py-2.5 text-right font-mono-num text-slate-400">
                        {s.volatility_20d_pct.toFixed(1)}%
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800/90 bg-[#0B1221] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">Sector Performance (%)</h2>
          <SectorPerformanceBarChart data={overview.sectors} />
          <div className="mt-3 space-y-2">
            {overview.sectors.slice(0, 4).map((sec) => (
              <div
                key={sec.sector}
                className="flex items-center justify-between rounded-lg border border-slate-800/80 bg-[#070C17] px-3 py-2 text-xs"
              >
                <span className="truncate text-slate-300">{sec.sector}</span>
                <span className="font-mono-num text-slate-400">
                  Top: <strong className="text-cyan-300">{sec.top_mover}</strong>
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Alerts & Recent Investigations */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-3 rounded-2xl border border-slate-800/90 bg-[#0B1221] p-4">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
              <Activity className="h-4 w-4 text-amber-400" />
              Recent Watchtower Alerts
            </h2>
            <button
              onClick={() => setActiveTab('watchtower')}
              className="text-xs text-cyan-400 hover:text-cyan-300"
            >
              View All
            </button>
          </div>
          {alerts.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-800 p-6 text-center text-xs text-slate-400">
              No Watchtower alerts recorded yet. Click "Run Demo Anomaly Workflow" above to detect & investigate.
            </div>
          ) : (
            <div className="space-y-3">
              {alerts.slice(0, 2).map((al) => (
                <AlertCard
                  key={al.id}
                  alert={al}
                  onOpenInvestigation={(invId) => {
                    setSelectedInvestigationId(invId)
                    setActiveTab('investigations')
                  }}
                />
              ))}
            </div>
          )}
        </div>

        <div className="space-y-3 rounded-2xl border border-slate-800/90 bg-[#0B1221] p-4">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
              <FileSearch className="h-4 w-4 text-cyan-400" />
              Recent AI Investigations
            </h2>
            <button
              onClick={() => setActiveTab('investigations')}
              className="text-xs text-cyan-400 hover:text-cyan-300"
            >
              Open Engine
            </button>
          </div>
          {investigations.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-800 p-6 text-center text-xs text-slate-400">
              No AI investigations generated yet. Trigger a scenario or run a manual investigation.
            </div>
          ) : (
            <div className="space-y-3">
              {investigations.slice(0, 3).map((inv) => (
                <div
                  key={inv.id}
                  onClick={() => {
                    setSelectedInvestigationId(inv.id)
                    setActiveTab('investigations')
                  }}
                  className="cursor-pointer rounded-xl border border-slate-800 bg-[#070C17] p-3.5 transition hover:border-cyan-500/40"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-white">
                      {inv.company_name} ({inv.symbol})
                    </span>
                    <span className="rounded bg-cyan-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-cyan-300">
                      {inv.confidence_level} confidence
                    </span>
                  </div>
                  <p className="mt-1.5 line-clamp-2 text-xs text-slate-400">{inv.report.what_happened}</p>
                  <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                    <span>{inv.agent_traces.length} Agents Executed</span>
                    <span>{new Date(inv.created_at).toLocaleString('en-IN')}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
