import React, { useEffect, useState } from 'react'
import { Briefcase, Plus, ShieldAlert, Trash2 } from 'lucide-react'
import { api } from '../api/client'
import { PortfolioHistoryChart } from '../components/Charts'
import { ProvenanceBadge } from '../components/ProvenanceBadge'
import { useApp } from '../context/AppContext'
import type { PortfolioAnalytics } from '../types'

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

export function PortfolioPage() {
  const { pushToast, refreshCounter } = useApp()
  const [data, setData] = useState<PortfolioAnalytics | null>(null)
  const [symbol, setSymbol] = useState('TCS')
  const [qty, setQty] = useState('10')
  const [avgPrice, setAvgPrice] = useState('4050')
  const [notes, setNotes] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const loadPortfolio = async () => {
    try {
      const res = await api.getPortfolio()
      setData(res)
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Portfolio error',
        detail: err instanceof Error ? err.message : 'Failed to load portfolio',
      })
    }
  }

  useEffect(() => {
    loadPortfolio()
  }, [refreshCounter])

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault()
    const q = parseFloat(qty)
    const p = parseFloat(avgPrice)
    if (isNaN(q) || q <= 0 || isNaN(p) || p <= 0) {
      pushToast({ type: 'error', title: 'Quantity and buy price must be positive numbers' })
      return
    }
    setSubmitting(true)
    try {
      const updated = await api.upsertHolding({
        symbol,
        quantity: q,
        average_buy_price: p,
        notes,
      })
      setData(updated)
      setNotes('')
      pushToast({ type: 'success', title: `Saved ${symbol} to hypothetical portfolio` })
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Failed to save holding',
        detail: err instanceof Error ? err.message : 'Error',
      })
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (sym: string) => {
    try {
      const updated = await api.deleteHolding(sym)
      setData(updated)
      pushToast({ type: 'info', title: `Removed ${sym} from portfolio` })
    } catch {
      pushToast({ type: 'error', title: `Failed to remove ${sym}` })
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-bold text-white">
            <Briefcase className="h-5 w-5 text-cyan-400" />
            Portfolio Risk Awareness (Hypothetical)
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            Track allocation weights, Herfindahl concentration (HHI), sector exposure & historical volatility. No trade execution or return guarantees.
          </p>
        </div>
        {data && <ProvenanceBadge provenance={data.provenance} />}
      </div>

      {/* Add Holding Form */}
      <form
        onSubmit={handleAdd}
        className="grid gap-3 rounded-2xl border border-slate-800 bg-[#0B1221] p-4 sm:grid-cols-5"
      >
        <div>
          <label className="block text-[11px] text-slate-400">NSE Symbol</label>
          <select
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 text-xs text-white outline-none focus:border-cyan-500"
          >
            {SYMBOLS.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-[11px] text-slate-400">Quantity</label>
          <input
            type="number"
            min="0.01"
            step="any"
            value={qty}
            onChange={(e) => setQty(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 font-mono-num text-xs text-white outline-none focus:border-cyan-500"
          />
        </div>
        <div>
          <label className="block text-[11px] text-slate-400">Avg Buy Price (₹)</label>
          <input
            type="number"
            min="0.01"
            step="any"
            value={avgPrice}
            onChange={(e) => setAvgPrice(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 font-mono-num text-xs text-white outline-none focus:border-cyan-500"
          />
        </div>
        <div>
          <label className="block text-[11px] text-slate-400">Notes (Optional)</label>
          <input
            type="text"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Core position"
            className="mt-1 w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 text-xs text-white outline-none focus:border-cyan-500"
          />
        </div>
        <div className="flex items-end">
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-gradient-to-r from-blue-600 to-cyan-500 py-2 text-xs font-semibold text-white hover:opacity-95 disabled:opacity-50"
          >
            <Plus className="h-3.5 w-3.5" />
            Add / Update
          </button>
        </div>
      </form>

      {data && (
        <>
          {/* KPI Summary */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-4">
              <div className="text-xs text-slate-400">Hypothetical Portfolio Value</div>
              <div className="mt-1 font-mono-num text-2xl font-bold text-white">
                ₹{data.total_current_value.toLocaleString('en-IN')}
              </div>
              <div className="mt-1 text-[11px] text-slate-500 font-mono-num">
                Invested: ₹{data.total_invested.toLocaleString('en-IN')}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-4">
              <div className="text-xs text-slate-400">Unrealized P&L</div>
              <div
                className={`mt-1 font-mono-num text-2xl font-bold ${
                  data.total_pnl >= 0 ? 'text-emerald-400' : 'text-rose-400'
                }`}
              >
                {data.total_pnl >= 0 ? '+' : ''}₹{data.total_pnl.toLocaleString('en-IN')}
              </div>
              <div className="mt-1 font-mono-num text-[11px] text-slate-400">
                ({data.total_pnl_pct >= 0 ? '+' : ''}
                {data.total_pnl_pct.toFixed(2)}%)
              </div>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-4">
              <div className="text-xs text-slate-400">Concentration Risk (HHI)</div>
              <div className="mt-1 font-mono-num text-2xl font-bold text-amber-300">
                {data.concentration_hhi.toFixed(0)}
              </div>
              <div className="mt-1 text-[11px] text-slate-300">
                {data.concentration_label} (Top: {data.top_holding_weight_pct.toFixed(1)}%)
              </div>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-4">
              <div className="text-xs text-slate-400">Historical Portfolio Volatility</div>
              <div className="mt-1 font-mono-num text-2xl font-bold text-violet-300">
                {data.estimated_portfolio_volatility_pct.toFixed(1)}%
              </div>
              <div className="mt-1 text-[11px] text-slate-500">Annualized 45-session baseline</div>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5 lg:col-span-2">
              <h2 className="mb-3 text-sm font-semibold text-white">Historical Portfolio Curve</h2>
              {data.historical_series.length > 0 ? (
                <PortfolioHistoryChart data={data.historical_series} />
              ) : (
                <div className="py-12 text-center text-xs text-slate-500">Add holdings to visualize historical curve.</div>
              )}
            </div>

            <div className="space-y-4">
              <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
                <h2 className="text-sm font-semibold text-white">Sector Exposure</h2>
                <div className="mt-3 space-y-2.5">
                  {data.sector_exposure.map((sec) => (
                    <div key={sec.sector} className="space-y-1 text-xs">
                      <div className="flex justify-between">
                        <span className="text-slate-300">{sec.sector}</span>
                        <span className="font-mono-num text-cyan-300">{sec.weight_pct.toFixed(1)}%</span>
                      </div>
                      <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-blue-500 to-cyan-400"
                          style={{ width: `${Math.min(100, sec.weight_pct)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-2xl border border-amber-500/30 bg-[#0B1221] p-4">
                <div className="flex items-center gap-2 text-xs font-semibold text-amber-300">
                  <ShieldAlert className="h-4 w-4" />
                  Risk Awareness Notes
                </div>
                <ul className="mt-2 space-y-1.5 text-xs text-slate-300">
                  {data.risk_notes.map((n, i) => (
                    <li key={i}>• {n}</li>
                  ))}
                </ul>
                <p className="mt-3 border-t border-slate-800 pt-2 text-[11px] text-slate-500">
                  {data.disclaimer}
                </p>
              </div>
            </div>
          </div>

          {/* Holdings Table */}
          <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
            <h2 className="mb-3 text-sm font-semibold text-white">Holdings Breakdown</h2>
            {data.holdings.length === 0 ? (
              <div className="py-6 text-center text-xs text-slate-500">No hypothetical holdings yet.</div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400">
                      <th className="pb-2 font-medium">Symbol</th>
                      <th className="pb-2 font-medium">Sector</th>
                      <th className="pb-2 text-right font-medium">Qty</th>
                      <th className="pb-2 text-right font-medium">Avg Buy</th>
                      <th className="pb-2 text-right font-medium">Current</th>
                      <th className="pb-2 text-right font-medium">Value</th>
                      <th className="pb-2 text-right font-medium">Weight</th>
                      <th className="pb-2 text-right font-medium">P&L</th>
                      <th className="pb-2 text-right font-medium">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60 font-mono-num">
                    {data.holdings.map((h) => (
                      <tr key={h.id}>
                        <td className="py-2.5 font-sans font-semibold text-white">{h.symbol}</td>
                        <td className="py-2.5 font-sans text-slate-400">{h.sector}</td>
                        <td className="py-2.5 text-right">{h.quantity}</td>
                        <td className="py-2.5 text-right">₹{h.average_buy_price.toFixed(2)}</td>
                        <td className="py-2.5 text-right">₹{h.current_price.toFixed(2)}</td>
                        <td className="py-2.5 text-right">₹{h.current_value.toLocaleString('en-IN')}</td>
                        <td className="py-2.5 text-right text-cyan-300">{h.allocation_pct.toFixed(1)}%</td>
                        <td
                          className={`py-2.5 text-right ${
                            h.unrealized_pnl >= 0 ? 'text-emerald-400' : 'text-rose-400'
                          }`}
                        >
                          {h.unrealized_pnl >= 0 ? '+' : ''}
                          {h.unrealized_pnl_pct.toFixed(2)}%
                        </td>
                        <td className="py-2.5 text-right">
                          <button
                            onClick={() => handleDelete(h.symbol)}
                            className="rounded p-1 text-slate-500 hover:bg-rose-500/15 hover:text-rose-400"
                            title="Remove holding"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}
