import { useEffect, useState } from 'react'
import { Play, Radar, RefreshCw, Sliders } from 'lucide-react'
import { api } from '../api/client'
import { AlertCard } from '../components/AlertCard'
import { useApp } from '../context/AppContext'
import type { AnomalyAlert, DemoScenario, ThresholdConfig } from '../types'

export function WatchtowerPage() {
  const { setActiveTab, setSelectedInvestigationId, setActiveScenarioId, pushToast, refreshCounter, triggerGlobalRefresh } =
    useApp()
  const [alerts, setAlerts] = useState<AnomalyAlert[]>([])
  const [scenarios, setScenarios] = useState<DemoScenario[]>([])
  const [thresholds, setThresholds] = useState<ThresholdConfig>({
    volume_z_threshold: 2.5,
    price_z_threshold: 2.5,
    volatility_ratio_threshold: 1.8,
    auto_investigate: true,
  })
  const [scanMatrix, setScanMatrix] = useState<
    Array<{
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
  >([])
  const [scanning, setScanning] = useState(false)
  const [savingCfg, setSavingCfg] = useState(false)

  const loadData = async () => {
    try {
      const [al, th, sc] = await Promise.all([api.getAlerts(), api.getThresholds(), api.getScenarios()])
      setAlerts(al)
      setThresholds(th)
      setScenarios(sc)
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Watchtower load error',
        detail: err instanceof Error ? err.message : 'Failed to load alerts',
      })
    }
  }

  useEffect(() => {
    loadData()
  }, [refreshCounter])

  const handleRunScan = async (scenarioId?: string) => {
    setScanning(true)
    try {
      if (scenarioId) setActiveScenarioId(scenarioId)
      const res = await api.runScan(scenarioId)
      setScanMatrix(res.scanned_symbols)
      pushToast({
        type: 'success',
        title: `Watchtower Scan Complete (${res.scanned_count} symbols)`,
        detail: `${res.anomalies_detected} anomaly detected, ${res.investigations_triggered} investigation(s) auto-run.`,
      })
      triggerGlobalRefresh()
      await loadData()
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Scan failed',
        detail: err instanceof Error ? err.message : 'Unknown error',
      })
    } finally {
      setScanning(false)
    }
  }

  const handleSaveThresholds = async () => {
    setSavingCfg(true)
    try {
      const updated = await api.updateThresholds(thresholds)
      setThresholds(updated)
      pushToast({ type: 'success', title: 'Watchtower thresholds updated' })
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Failed to save thresholds',
        detail: err instanceof Error ? err.message : 'Invalid input',
      })
    } finally {
      setSavingCfg(false)
    }
  }

  const handleStatusChange = async (alertId: string, status: AnomalyAlert['status']) => {
    try {
      await api.updateAlertStatus(alertId, status)
      pushToast({ type: 'info', title: `Alert marked ${status}` })
      await loadData()
    } catch (err) {
      pushToast({ type: 'error', title: 'Status update failed' })
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-bold text-white">
            <Radar className="h-5 w-5 text-cyan-400" />
            Autonomous Market Watchtower
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            Python statistical anomaly engine (Volume Z-Score, Return Z-Score, 5d/20d Volatility Ratio, Scikit-learn Isolation Forest).
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => handleRunScan()}
            disabled={scanning}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 px-4 py-2.5 text-xs font-semibold text-white shadow-lg shadow-cyan-500/20 hover:opacity-95 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${scanning ? 'animate-spin' : ''}`} />
            {scanning ? 'Scanning Watchlist...' : 'Run Watchtower Scan Now'}
          </button>
        </div>
      </div>

      {/* Threshold Configurator + Demo Scenario Triggers */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
            <Sliders className="h-4 w-4 text-violet-400" />
            Statistical Detection Thresholds
          </h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            <div>
              <label className="block text-xs text-slate-400">Volume Z-Score (σ)</label>
              <input
                type="number"
                step="0.1"
                min="1"
                max="6"
                value={thresholds.volume_z_threshold}
                onChange={(e) =>
                  setThresholds((p) => ({ ...p, volume_z_threshold: parseFloat(e.target.value) || 2.5 }))
                }
                className="mt-1 w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 font-mono-num text-sm text-white outline-none focus:border-cyan-500"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400">Price Return Z (σ)</label>
              <input
                type="number"
                step="0.1"
                min="1"
                max="6"
                value={thresholds.price_z_threshold}
                onChange={(e) =>
                  setThresholds((p) => ({ ...p, price_z_threshold: parseFloat(e.target.value) || 2.5 }))
                }
                className="mt-1 w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 font-mono-num text-sm text-white outline-none focus:border-cyan-500"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400">Volatility Ratio (5d/20d)</label>
              <input
                type="number"
                step="0.1"
                min="1.1"
                max="5"
                value={thresholds.volatility_ratio_threshold}
                onChange={(e) =>
                  setThresholds((p) => ({ ...p, volatility_ratio_threshold: parseFloat(e.target.value) || 1.8 }))
                }
                className="mt-1 w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 font-mono-num text-sm text-white outline-none focus:border-cyan-500"
              />
            </div>
          </div>

          <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={thresholds.auto_investigate}
                onChange={(e) => setThresholds((p) => ({ ...p, auto_investigate: e.target.checked }))}
                className="rounded border-slate-700 bg-slate-900 text-cyan-500"
              />
              Automatically launch 7-Agent Investigation when anomaly is detected
            </label>
            <button
              onClick={handleSaveThresholds}
              disabled={savingCfg}
              className="rounded-lg border border-slate-700 bg-slate-800 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-700"
            >
              {savingCfg ? 'Saving...' : 'Save Thresholds'}
            </button>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
          <h2 className="text-sm font-semibold text-white">Replay Documented Historical Scenarios</h2>
          <p className="mt-1 text-xs text-slate-400">
            Test the full anomaly → alert → multi-agent investigation pipeline on labelled Indian market events.
          </p>
          <div className="mt-3 space-y-2.5">
            {scenarios.map((sc) => (
              <div
                key={sc.id}
                className="flex items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#070C17] px-3.5 py-2.5"
              >
                <div className="min-w-0">
                  <div className="truncate text-xs font-semibold text-slate-100">{sc.title}</div>
                  <div className="text-[11px] text-slate-500">{sc.event_date_reference}</div>
                </div>
                <button
                  onClick={() => handleRunScan(sc.id)}
                  disabled={scanning}
                  className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-cyan-500/15 px-3 py-1.5 text-xs font-semibold text-cyan-300 ring-1 ring-cyan-500/30 hover:bg-cyan-500/25"
                >
                  <Play className="h-3 w-3" />
                  Run
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Latest Scan Telemetry Matrix */}
      {scanMatrix.length > 0 && (
        <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
          <h2 className="mb-3 text-sm font-semibold text-white">Latest Statistical Scan Telemetry</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="pb-2 font-medium">Symbol</th>
                  <th className="pb-2 text-right font-medium">Close (₹)</th>
                  <th className="pb-2 text-right font-medium">Change</th>
                  <th className="pb-2 text-right font-medium">Vol Ratio</th>
                  <th className="pb-2 text-right font-medium">Vol Z</th>
                  <th className="pb-2 text-right font-medium">Return Z</th>
                  <th className="pb-2 text-right font-medium">Vol Exp</th>
                  <th className="pb-2 text-center font-medium">IsoForest</th>
                  <th className="pb-2 text-right font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono-num">
                {scanMatrix.map((row) => (
                  <tr key={row.symbol} className="hover:bg-slate-800/30">
                    <td className="py-2 font-sans font-semibold text-white">{row.symbol}</td>
                    <td className="py-2 text-right">₹{row.price.toLocaleString('en-IN')}</td>
                    <td className={`py-2 text-right ${row.change_pct >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {row.change_pct >= 0 ? '+' : ''}
                      {row.change_pct.toFixed(2)}%
                    </td>
                    <td className="py-2 text-right">{row.volume_ratio.toFixed(2)}x</td>
                    <td className="py-2 text-right text-cyan-300">{row.volume_z_score.toFixed(2)}σ</td>
                    <td className="py-2 text-right">{row.price_return_z_score.toFixed(2)}σ</td>
                    <td className="py-2 text-right">{row.volatility_ratio.toFixed(2)}x</td>
                    <td className="py-2 text-center">
                      {row.isolation_forest_flagged ? (
                        <span className="rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] text-rose-300">OUTLIER</span>
                      ) : (
                        <span className="text-slate-500">Normal</span>
                      )}
                    </td>
                    <td className="py-2 text-right font-sans">
                      {row.is_anomaly ? (
                        <span className="rounded bg-amber-500/20 px-2 py-0.5 text-[11px] font-semibold uppercase text-amber-300">
                          {row.severity}
                        </span>
                      ) : (
                        <span className="text-emerald-400">Normal</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Alert Centre */}
      <div className="space-y-3">
        <h2 className="text-sm font-semibold text-white">Alert Centre ({alerts.length})</h2>
        {alerts.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-800 bg-[#0B1221] p-8 text-center text-xs text-slate-400">
            No alerts generated yet. Click "Run Watchtower Scan Now" above to run statistical anomaly detection.
          </div>
        ) : (
          <div className="grid gap-4 lg:grid-cols-2">
            {alerts.map((al) => (
              <AlertCard
                key={al.id}
                alert={al}
                onOpenInvestigation={(invId) => {
                  setSelectedInvestigationId(invId)
                  setActiveTab('investigations')
                }}
                onUpdateStatus={handleStatusChange}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
