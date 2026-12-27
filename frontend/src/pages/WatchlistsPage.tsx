import React, { useEffect, useState } from 'react'
import { Eye, Plus, Trash2 } from 'lucide-react'
import { api } from '../api/client'
import { useApp } from '../context/AppContext'
import type { WatchlistItem } from '../types'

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

export function WatchlistsPage() {
  const { pushToast, setSelectedSymbol, setActiveTab, refreshCounter } = useApp()
  const [items, setItems] = useState<WatchlistItem[]>([])
  const [symbol, setSymbol] = useState('ICICIBANK')
  const [volZ, setVolZ] = useState('2.5')
  const [priceZ, setPriceZ] = useState('2.5')
  const [volRatio, setVolRatio] = useState('1.8')
  const [autoInv, setAutoInv] = useState(true)

  const load = async () => {
    try {
      const list = await api.getWatchlists()
      setItems(list)
    } catch {
      pushToast({ type: 'error', title: 'Could not load watchlists' })
    }
  }

  useEffect(() => {
    load()
  }, [refreshCounter])

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await api.upsertWatchlist({
        symbol,
        volume_z_threshold: parseFloat(volZ) || 2.5,
        price_z_threshold: parseFloat(priceZ) || 2.5,
        volatility_ratio_threshold: parseFloat(volRatio) || 1.8,
        auto_investigate: autoInv,
      })
      pushToast({ type: 'success', title: `Watchlist rule saved for ${symbol}` })
      await load()
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Save failed',
        detail: err instanceof Error ? err.message : 'Error',
      })
    }
  }

  const handleDelete = async (sym: string) => {
    try {
      await api.deleteWatchlist(sym)
      pushToast({ type: 'info', title: `Removed ${sym} from watchlist` })
      await load()
    } catch {
      pushToast({ type: 'error', title: 'Remove failed' })
    }
  }

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
        <h1 className="flex items-center gap-2 text-lg font-bold text-white">
          <Eye className="h-5 w-5 text-cyan-400" />
          Monitored Watchlists & Thresholds
        </h1>
        <p className="mt-1 text-xs text-slate-400">
          Configure which NSE/BSE equities the Autonomous Watchtower monitors and their per-stock anomaly thresholds.
        </p>
      </div>

      <form
        onSubmit={handleSave}
        className="grid gap-3 rounded-2xl border border-slate-800 bg-[#0B1221] p-4 sm:grid-cols-6"
      >
        <div>
          <label className="block text-[11px] text-slate-400">Symbol</label>
          <select
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 text-xs text-white"
          >
            {SYMBOLS.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-[11px] text-slate-400">Vol Z (σ)</label>
          <input
            type="number"
            step="0.1"
            min="1"
            max="6"
            value={volZ}
            onChange={(e) => setVolZ(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 font-mono-num text-xs text-white"
          />
        </div>
        <div>
          <label className="block text-[11px] text-slate-400">Price Z (σ)</label>
          <input
            type="number"
            step="0.1"
            min="1"
            max="6"
            value={priceZ}
            onChange={(e) => setPriceZ(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 font-mono-num text-xs text-white"
          />
        </div>
        <div>
          <label className="block text-[11px] text-slate-400">Vol Ratio</label>
          <input
            type="number"
            step="0.1"
            min="1.1"
            max="5"
            value={volRatio}
            onChange={(e) => setVolRatio(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 font-mono-num text-xs text-white"
          />
        </div>
        <div className="flex items-end pb-2">
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={autoInv}
              onChange={(e) => setAutoInv(e.target.checked)}
              className="rounded border-slate-700 bg-slate-900"
            />
            Auto-Investigate
          </label>
        </div>
        <div className="flex items-end">
          <button
            type="submit"
            className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-gradient-to-r from-blue-600 to-cyan-500 py-2 text-xs font-semibold text-white"
          >
            <Plus className="h-3.5 w-3.5" />
            Save Rule
          </button>
        </div>
      </form>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {items.map((w) => (
          <div key={w.id} className="rounded-2xl border border-slate-800 bg-[#0B1221] p-4">
            <div className="flex items-start justify-between">
              <div>
                <button
                  onClick={() => {
                    setSelectedSymbol(w.symbol)
                    setActiveTab('market')
                  }}
                  className="text-sm font-bold text-cyan-300 hover:underline"
                >
                  {w.symbol} ({w.exchange})
                </button>
                <div className="text-xs text-slate-300">{w.company_name}</div>
                <div className="text-[11px] text-slate-500">{w.sector}</div>
              </div>
              <button
                onClick={() => handleDelete(w.symbol)}
                className="rounded p-1 text-slate-500 hover:bg-rose-500/15 hover:text-rose-400"
                title="Remove from watchlist"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-3 grid grid-cols-3 gap-2 rounded-xl border border-slate-800 bg-[#070C17] p-2.5 text-center font-mono-num text-xs">
              <div>
                <div className="text-[10px] text-slate-500">Vol Z</div>
                <div className="text-cyan-300">{w.volume_z_threshold}σ</div>
              </div>
              <div>
                <div className="text-[10px] text-slate-500">Price Z</div>
                <div className="text-cyan-300">{w.price_z_threshold}σ</div>
              </div>
              <div>
                <div className="text-[10px] text-slate-500">Vol Exp</div>
                <div className="text-violet-300">{w.volatility_ratio_threshold}x</div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
