import { useEffect, useState } from 'react'
import { Building2, FileSearch, Shield } from 'lucide-react'
import { api } from '../api/client'
import { useApp } from '../context/AppContext'
import type { CompanyProfile } from '../types'

export function BusinessIntelligencePage() {
  const { selectedSymbol, setSelectedSymbol, setActiveTab, setSelectedInvestigationId, pushToast } = useApp()
  const [profiles, setProfiles] = useState<CompanyProfile[]>([])
  const [active, setActive] = useState<CompanyProfile | null>(null)
  const [runningInv, setRunningInv] = useState(false)

  useEffect(() => {
    api.getBusinessProfiles().then((list) => {
      setProfiles(list)
      const match = list.find((p) => p.symbol === selectedSymbol) || list[0]
      setActive(match || null)
    })
  }, [selectedSymbol])

  const handleInvestigate = async (sym: string) => {
    setRunningInv(true)
    try {
      const rec = await api.runManualInvestigation(sym)
      setSelectedInvestigationId(rec.id)
      setActiveTab('investigations')
      pushToast({ type: 'success', title: `Business + Multi-Agent report ready for ${sym}` })
    } catch {
      pushToast({ type: 'error', title: 'Could not launch investigation' })
    } finally {
      setRunningInv(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-bold text-white">
            <Building2 className="h-5 w-5 text-cyan-400" />
            Business Intelligence Centre
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            Company profiles, revenue segments, operational risks, corporate disclosures & sector comparisons.
          </p>
        </div>

        <select
          value={active?.symbol || selectedSymbol}
          onChange={(e) => setSelectedSymbol(e.target.value)}
          className="rounded-xl border border-slate-800 bg-[#070C17] px-3 py-2 text-xs font-semibold text-white outline-none focus:border-cyan-500"
        >
          {profiles.map((p) => (
            <option key={p.symbol} value={p.symbol}>
              {p.symbol} — {p.company_name}
            </option>
          ))}
        </select>
      </div>

      {active && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-4 rounded-2xl border border-slate-800 bg-[#0B1221] p-5 lg:col-span-2">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <span className="rounded bg-violet-500/15 px-2.5 py-0.5 text-xs font-semibold text-violet-300">
                  {active.sector} · {active.industry}
                </span>
                <h2 className="mt-2 text-xl font-bold text-white">
                  {active.company_name} ({active.symbol})
                </h2>
                <div className="text-xs text-slate-400">
                  HQ: {active.headquarters} · Exchange: {active.exchange}
                </div>
              </div>
              <button
                onClick={() => handleInvestigate(active.symbol)}
                disabled={runningInv}
                className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600/20 px-3.5 py-2 text-xs font-semibold text-blue-300 ring-1 ring-blue-500/30 hover:bg-blue-600/30"
              >
                <FileSearch className="h-3.5 w-3.5" />
                {runningInv ? 'Running...' : 'Run Full Investigation'}
              </button>
            </div>

            <p className="text-xs leading-relaxed text-slate-300">{active.business_summary}</p>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Revenue Segments</h3>
              <div className="mt-2 flex flex-wrap gap-2">
                {active.revenue_segments.map((seg) => (
                  <span
                    key={seg}
                    className="rounded-lg border border-slate-800 bg-[#070C17] px-3 py-1 text-xs text-cyan-300"
                  >
                    {seg}
                  </span>
                ))}
              </div>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Operational Risk Factors
              </h3>
              <ul className="mt-2 space-y-2 text-xs text-slate-300">
                {active.key_operational_risks.map((risk, idx) => (
                  <li key={idx} className="flex gap-2 rounded-lg border border-slate-800/80 bg-[#070C17] p-2.5">
                    <span className="text-amber-400">•</span>
                    <span>{risk}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-cyan-500/25 bg-cyan-500/5 p-3.5">
              <div className="flex items-center gap-2 text-xs font-semibold text-cyan-300">
                <Shield className="h-4 w-4" />
                Cyber & Digital Resilience Profile
              </div>
              <p className="mt-1 text-xs leading-relaxed text-slate-300">{active.cyber_exposure_profile}</p>
            </div>
          </div>

          <div className="space-y-4">
            <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
              <h3 className="text-sm font-semibold text-white">Reference Fundamentals</h3>
              <div className="mt-3 space-y-2">
                {Object.entries(active.fundamentals).map(([k, v]) => (
                  <div
                    key={k}
                    className="flex items-center justify-between rounded-lg border border-slate-800/70 bg-[#070C17] px-3 py-2 text-xs"
                  >
                    <span className="capitalize text-slate-400">{k.replaceAll('_', ' ')}</span>
                    <span className="font-mono-num font-semibold text-white">{String(v ?? 'N/A')}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
              <h3 className="text-sm font-semibold text-white">Corporate Announcements</h3>
              {active.recent_announcements.length === 0 ? (
                <p className="mt-2 text-xs text-slate-500">No historical announcement digests attached for this ticker.</p>
              ) : (
                <div className="mt-3 space-y-2.5">
                  {active.recent_announcements.map((a, idx) => (
                    <div key={idx} className="rounded-xl border border-slate-800 bg-[#070C17] p-3 text-xs">
                      <div className="text-[10px] text-cyan-400">
                        {a.date} · {a.source}
                      </div>
                      <div className="mt-1 font-semibold text-slate-100">{a.title}</div>
                      <p className="mt-1 text-slate-400">{a.summary}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
