import { useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2, ExternalLink, ShieldAlert, ShieldCheck } from 'lucide-react'
import { api } from '../api/client'
import type { CyberIncident } from '../types'

const CYBER_CATS = ['all', 'corporate_breach', 'financial_phishing', 'investment_scam', 'sector_advisory', 'source_warning']

export function CyberCentrePage() {
  const [incidents, setIncidents] = useState<CyberIncident[]>([])
  const [category, setCategory] = useState('all')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    api
      .getCyber(undefined, category)
      .then(setIncidents)
      .finally(() => setLoading(false))
  }, [category])

  const statusBadge = (status: CyberIncident['verification_status']) => {
    if (status === 'confirmed_public_disclosure')
      return 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
    if (status === 'official_advisory')
      return 'border-cyan-500/40 bg-cyan-500/10 text-cyan-300'
    return 'border-rose-500/40 bg-rose-500/10 text-rose-300'
  }

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="flex items-center gap-2 text-lg font-bold text-white">
              <ShieldAlert className="h-5 w-5 text-cyan-400" />
              Cybersecurity Intelligence Centre
            </h1>
            <p className="mt-1 text-xs text-slate-400">
              Monitors public CERT-In advisories, SEBI/I4C financial-scam alerts, confirmed corporate disclosures, and source credibility.
            </p>
          </div>
          <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-[11px] text-emerald-300">
            Passive Public-Source Monitoring Only · No Intrusive Testing
          </div>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {CYBER_CATS.map((c) => (
          <button
            key={c}
            onClick={() => setCategory(c)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium capitalize transition ${
              category === c
                ? 'bg-cyan-500/20 text-cyan-300 ring-1 ring-cyan-500/40'
                : 'border border-slate-800 bg-[#0B1221] text-slate-400 hover:text-slate-200'
            }`}
          >
            {c.replace('_', ' ')}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="h-64 animate-pulse rounded-2xl bg-slate-900/70" />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {incidents.map((inc) => (
            <div key={inc.id} className="flex flex-col justify-between rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span
                    className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[10px] font-semibold uppercase ${statusBadge(
                      inc.verification_status
                    )}`}
                  >
                    {inc.verification_status === 'unverified_report' ? (
                      <AlertTriangle className="h-3 w-3" />
                    ) : (
                      <CheckCircle2 className="h-3 w-3" />
                    )}
                    {inc.verification_status.replaceAll('_', ' ')}
                  </span>
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-semibold uppercase text-amber-300">
                    {inc.severity} risk
                  </span>
                </div>

                <h3 className="mt-2.5 text-sm font-bold text-white">{inc.title}</h3>
                <div className="mt-1 text-xs text-cyan-300">
                  Entity: {inc.affected_entity} · Sector: {inc.sector}
                </div>
                <p className="mt-2 text-xs leading-relaxed text-slate-300">{inc.summary}</p>

                <div className="mt-3 rounded-xl border border-slate-800 bg-[#070C17] p-3">
                  <div className="text-[11px] font-semibold text-violet-300">
                    Listed-Company & Business Impact Assessment
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-300">{inc.business_impact_analysis}</p>
                </div>

                <div className="mt-2.5 flex items-start gap-2 rounded-lg bg-slate-900/60 p-2.5 text-[11px] text-slate-400">
                  <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan-400" />
                  <span>{inc.credibility_notes}</span>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 pt-3 text-[11px]">
                <div className="flex flex-wrap gap-1.5">
                  {inc.related_symbols.map((sym) => (
                    <span
                      key={sym}
                      className="rounded border border-slate-700 bg-[#070C17] px-2 py-0.5 font-mono-num text-cyan-300"
                    >
                      {sym}
                    </span>
                  ))}
                </div>
                <a
                  href={inc.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-cyan-400 hover:underline"
                >
                  {inc.source_name}
                  <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
