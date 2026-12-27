import { useEffect, useState } from 'react'
import { FileSearch, LineChart } from 'lucide-react'
import { api } from '../api/client'
import { PriceVolumeAnomalyChart } from '../components/Charts'
import { ProvenanceBadge } from '../components/ProvenanceBadge'
import { useApp } from '../context/AppContext'
import type { OHLCVPoint, ProvenanceMeta, StockSnapshot } from '../types'

const SYMBOLS = [
  'HDFCBANK',
  'INFY',
  'RELIANCE',
  'TCS',
  'ICICIBANK',
  'SBIN',
  'TATAMOTORS',
  'BHARTIARTL',
  'SUNPHARMA',
  'ITC',
  'LT',
  'CDSL',
]

export function MarketIntelligencePage() {
  const {
    selectedSymbol,
    setSelectedSymbol,
    activeScenarioId,
    setActiveTab,
    setSelectedInvestigationId,
    pushToast,
  } = useApp()

  const [snapshot, setSnapshot] = useState<StockSnapshot | null>(null)
  const [series, setSeries] = useState<OHLCVPoint[]>([])
  const [provenance, setProvenance] = useState<ProvenanceMeta | null>(null)
  const [loading, setLoading] = useState(true)
  const [investigating, setInvestigating] = useState(false)

  useEffect(() => {
    let mounted = true
    setLoading(true)
    api
      .getStockHistory(selectedSymbol, 60, activeScenarioId)
      .then((res) => {
        if (!mounted) return
        setSnapshot(res.snapshot)
        setSeries(res.series)
        setProvenance(res.provenance)
      })
      .catch((err) => {
        pushToast({
          type: 'error',
          title: 'Failed to load stock chart',
          detail: err instanceof Error ? err.message : 'Unknown error',
        })
      })
      .finally(() => {
        if (mounted) setLoading(false)
      })
    return () => {
      mounted = false
    }
  }, [selectedSymbol, activeScenarioId])

  const handleInvestigateStock = async () => {
    setInvestigating(true)
    try {
      const rec = await api.runManualInvestigation(selectedSymbol, activeScenarioId)
      setSelectedInvestigationId(rec.id)
      setActiveTab('investigations')
      pushToast({ type: 'success', title: `Investigation complete for ${selectedSymbol}` })
    } catch (err) {
      pushToast({ type: 'error', title: 'Investigation failed' })
    } finally {
      setInvestigating(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-bold text-white">
            <LineChart className="h-5 w-5 text-cyan-400" />
            Market Intelligence & Statistical Baselines
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            60-session price action, 20-day rolling volume baseline, and statistical outlier detection.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={selectedSymbol}
            onChange={(e) => setSelectedSymbol(e.target.value)}
            className="rounded-xl border border-slate-800 bg-[#070C17] px-3 py-2 text-xs font-semibold text-white outline-none focus:border-cyan-500"
          >
            {SYMBOLS.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <button
            onClick={handleInvestigateStock}
            disabled={investigating}
            className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600/20 px-3.5 py-2 text-xs font-semibold text-blue-300 ring-1 ring-blue-500/30 hover:bg-blue-600/30"
          >
            <FileSearch className="h-3.5 w-3.5" />
            {investigating ? 'Investigating...' : `Investigate ${selectedSymbol}`}
          </button>
        </div>
      </div>

      {loading && !snapshot ? (
        <div className="h-96 animate-pulse rounded-2xl bg-slate-900/70" />
      ) : snapshot ? (
        <>
          <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="rounded bg-cyan-500/15 px-2 py-0.5 font-mono-num text-xs font-bold text-cyan-300">
                    {snapshot.nse_ticker}
                  </span>
                  <span className="text-xs text-slate-400">BSE: {snapshot.bse_code}</span>
                  <span className="text-xs text-violet-300">· {snapshot.sector}</span>
                </div>
                <h2 className="mt-1.5 text-xl font-bold text-white">{snapshot.company_name}</h2>
                <div className="mt-2 flex items-baseline gap-3">
                  <span className="font-mono-num text-3xl font-bold text-white">
                    ₹{snapshot.price.toLocaleString('en-IN')}
                  </span>
                  <span
                    className={`font-mono-num text-sm font-semibold ${
                      snapshot.change_percent >= 0 ? 'text-emerald-400' : 'text-rose-400'
                    }`}
                  >
                    {snapshot.change >= 0 ? '+' : ''}
                    {snapshot.change.toFixed(2)} ({snapshot.change_percent >= 0 ? '+' : ''}
                    {snapshot.change_percent.toFixed(2)}%)
                  </span>
                </div>
              </div>
              <ProvenanceBadge provenance={provenance} />
            </div>

            <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">
              <div className="rounded-xl border border-slate-800 bg-[#070C17] p-3">
                <div className="text-[11px] text-slate-400">Session Volume</div>
                <div className="mt-1 font-mono-num text-sm font-semibold text-white">
                  {(snapshot.volume / 1_000_000).toFixed(2)}M
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#070C17] p-3">
                <div className="text-[11px] text-slate-400">Volume vs 20D Avg</div>
                <div
                  className={`mt-1 font-mono-num text-sm font-semibold ${
                    snapshot.volume_ratio >= 2.2 ? 'text-amber-300' : 'text-cyan-300'
                  }`}
                >
                  {snapshot.volume_ratio.toFixed(2)}x
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#070C17] p-3">
                <div className="text-[11px] text-slate-400">20D Volatility</div>
                <div className="mt-1 font-mono-num text-sm font-semibold text-violet-300">
                  {snapshot.volatility_20d_pct.toFixed(1)}%
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#070C17] p-3">
                <div className="text-[11px] text-slate-400">Market Cap</div>
                <div className="mt-1 font-mono-num text-sm font-semibold text-white">
                  ₹{snapshot.market_cap_cr.toLocaleString('en-IN')} Cr
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#070C17] p-3">
                <div className="text-[11px] text-slate-400">P/E Ratio</div>
                <div className="mt-1 font-mono-num text-sm font-semibold text-white">
                  {snapshot.pe_ratio ?? 'N/A'}
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#070C17] p-3">
                <div className="text-[11px] text-slate-400">52W Range</div>
                <div className="mt-1 font-mono-num text-xs font-semibold text-slate-300">
                  ₹{snapshot.week_52_low} – ₹{snapshot.week_52_high}
                </div>
              </div>
            </div>

            <div className="mt-6">
              <PriceVolumeAnomalyChart data={series} symbol={snapshot.symbol} />
            </div>
          </div>
        </>
      ) : null}
    </div>
  )
}
