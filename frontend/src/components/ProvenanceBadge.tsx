import { AlertTriangle, Clock, Database, Radio } from 'lucide-react'
import type { ProvenanceMeta } from '../types'

export function ProvenanceBadge({
  provenance,
  compact = false,
}: {
  provenance?: ProvenanceMeta | null
  compact?: boolean
}) {
  if (!provenance) return null

  const isLive = provenance.is_live
  const label = isLive
    ? 'LIVE / DELAYED FEED'
    : provenance.data_mode === 'simulated_demo'
      ? 'SIMULATED DEMO'
      : 'HISTORICAL REPLAY / DEMO'

  const timeFormatted = (() => {
    try {
      return new Date(provenance.retrieved_at).toLocaleTimeString('en-IN', {
        hour: '2-digit',
        minute: '2-digit',
      })
    } catch {
      return ''
    }
  })()

  return (
    <div
      title={provenance.disclaimer}
      className={`inline-flex items-center gap-2 rounded-lg border px-2.5 py-1 text-xs ${
        isLive
          ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
          : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
      }`}
    >
      {isLive ? <Radio className="h-3.5 w-3.5 animate-pulse" /> : <AlertTriangle className="h-3.5 w-3.5" />}
      <span className="font-semibold tracking-wide">{label}</span>
      {!compact && (
        <>
          <span className="text-slate-500">|</span>
          <span className="inline-flex items-center gap-1 text-slate-300">
            <Database className="h-3 w-3 text-slate-400" />
            {provenance.data_source}
          </span>
          {timeFormatted && (
            <>
              <span className="text-slate-500">|</span>
              <span className="inline-flex items-center gap-1 font-mono-num text-slate-400">
                <Clock className="h-3 w-3" />
                {timeFormatted} IST
              </span>
            </>
          )}
        </>
      )}
    </div>
  )
}
