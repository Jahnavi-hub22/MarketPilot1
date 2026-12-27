import { Activity, ArrowUpRight, CheckCircle2, FileSearch, ShieldAlert } from 'lucide-react'
import type { AnomalyAlert } from '../types'

const severityStyles: Record<string, string> = {
  critical: 'border-rose-500/40 bg-rose-500/10 text-rose-300',
  high: 'border-amber-500/40 bg-amber-500/10 text-amber-300',
  medium: 'border-cyan-500/40 bg-cyan-500/10 text-cyan-300',
  low: 'border-slate-600/50 bg-slate-700/20 text-slate-300',
}

export function AlertCard({
  alert,
  onOpenInvestigation,
  onTriggerInvestigation,
  onUpdateStatus,
}: {
  alert: AnomalyAlert
  onOpenInvestigation?: (invId: string) => void
  onTriggerInvestigation?: (symbol: string) => void
  onUpdateStatus?: (alertId: string, status: AnomalyAlert['status']) => void
}) {
  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#0B1221] p-4 transition hover:border-slate-700">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wider ${
                severityStyles[alert.severity] || severityStyles.medium
              }`}
            >
              <ShieldAlert className="h-3 w-3" />
              {alert.severity}
            </span>
            <span className="rounded-md bg-slate-800/90 px-2 py-0.5 text-xs font-medium text-cyan-300">
              {alert.anomaly_type}
            </span>
            <span className="rounded-md bg-slate-800/70 px-2 py-0.5 text-[11px] text-slate-400">
              {alert.data_mode === 'live_delayed' ? 'LIVE DELAYED' : 'HISTORICAL DEMO'}
            </span>
          </div>
          <h4 className="text-sm font-semibold text-slate-100">{alert.title}</h4>
          <p className="text-xs leading-relaxed text-slate-400">{alert.explanation}</p>
        </div>

        <div className="text-right text-xs text-slate-500">
          <div className="font-mono-num">
            {new Date(alert.detected_at).toLocaleString('en-IN', {
              month: 'short',
              day: 'numeric',
              hour: '2-digit',
              minute: '2-digit',
            })}
          </div>
          <div className="mt-1 capitalize text-slate-400">Status: {alert.status}</div>
        </div>
      </div>

      <div className="mt-3 grid grid-cols-2 gap-2 rounded-lg border border-slate-800/80 bg-[#070C17] p-2.5 text-xs sm:grid-cols-4">
        <div>
          <span className="text-slate-500">Volume Z</span>
          <div className="font-mono-num font-semibold text-cyan-300">
            {alert.metrics.volume_z_score >= 0 ? '+' : ''}
            {alert.metrics.volume_z_score.toFixed(2)}σ ({alert.metrics.volume_ratio.toFixed(2)}x)
          </div>
        </div>
        <div>
          <span className="text-slate-500">Return Z</span>
          <div
            className={`font-mono-num font-semibold ${
              alert.metrics.price_change_pct >= 0 ? 'text-emerald-400' : 'text-rose-400'
            }`}
          >
            {alert.metrics.price_return_z_score >= 0 ? '+' : ''}
            {alert.metrics.price_return_z_score.toFixed(2)}σ ({alert.metrics.price_change_pct >= 0 ? '+' : ''}
            {alert.metrics.price_change_pct.toFixed(2)}%)
          </div>
        </div>
        <div>
          <span className="text-slate-500">Volatility Ratio</span>
          <div className="font-mono-num font-semibold text-violet-300">
            {alert.metrics.volatility_ratio.toFixed(2)}x (5d/20d)
          </div>
        </div>
        <div>
          <span className="text-slate-500">Isolation Forest</span>
          <div className="font-mono-num font-semibold text-slate-200">
            {alert.metrics.isolation_forest_flagged ? 'Outlier Flagged' : 'Within Cluster'}
          </div>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <span className="text-[11px] text-slate-500">Source: {alert.data_source}</span>
        <div className="flex flex-wrap items-center gap-2">
          {alert.investigation_id && onOpenInvestigation ? (
            <button
              onClick={() => onOpenInvestigation(alert.investigation_id!)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500/15 px-3 py-1.5 text-xs font-medium text-cyan-300 ring-1 ring-cyan-500/30 transition hover:bg-cyan-500/25"
            >
              <FileSearch className="h-3.5 w-3.5" />
              View AI Investigation
              <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          ) : (
            onTriggerInvestigation && (
              <button
                onClick={() => onTriggerInvestigation(alert.symbol)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600/20 px-3 py-1.5 text-xs font-medium text-blue-300 ring-1 ring-blue-500/30 transition hover:bg-blue-600/30"
              >
                <Activity className="h-3.5 w-3.5" />
                Investigate Now
              </button>
            )
          )}
          {onUpdateStatus && alert.status !== 'resolved' && (
            <button
              onClick={() => onUpdateStatus(alert.id, 'resolved')}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1.5 text-xs text-slate-300 transition hover:bg-slate-800"
            >
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              Resolve
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
