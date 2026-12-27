import { useEffect, useState } from 'react'
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Cpu,
  ExternalLink,
  FileSearch,
  HelpCircle,
  Play,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { api } from '../api/client'
import { useApp } from '../context/AppContext'
import type { InvestigationRecord } from '../types'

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

export function InvestigationsPage() {
  const { selectedInvestigationId, setSelectedInvestigationId, setActiveTab, setSelectedSymbol, pushToast, refreshCounter } =
    useApp()

  const [investigations, setInvestigations] = useState<InvestigationRecord[]>([])
  const [activeInv, setActiveInv] = useState<InvestigationRecord | null>(null)
  const [manualSymbol, setManualSymbol] = useState('INFY')
  const [running, setRunning] = useState(false)
  const [beginnerView, setBeginnerView] = useState(true)

  const loadList = async () => {
    try {
      const list = await api.getInvestigations()
      setInvestigations(list)
      if (selectedInvestigationId) {
        const match = list.find((i) => i.id === selectedInvestigationId)
        if (match) {
          setActiveInv(match)
          return
        }
      }
      if (!activeInv && list.length > 0) {
        setActiveInv(list[0])
      }
    } catch {
      // handled gracefully
    }
  }

  useEffect(() => {
    loadList()
  }, [selectedInvestigationId, refreshCounter])

  const handleManualInvestigate = async () => {
    setRunning(true)
    try {
      const rec = await api.runManualInvestigation(manualSymbol)
      setSelectedInvestigationId(rec.id)
      setActiveInv(rec)
      pushToast({
        type: 'success',
        title: `7-Agent Investigation Completed for ${rec.symbol}`,
        detail: `Confidence: ${rec.confidence_level} · ${rec.agent_traces.length} agents executed`,
      })
      await loadList()
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Investigation failed',
        detail: err instanceof Error ? err.message : 'Error running agents',
      })
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Top Manual Launcher */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-bold text-white">
            <FileSearch className="h-5 w-5 text-cyan-400" />
            AI Market Investigation Engine
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            LangGraph 7-agent orchestration connecting market baselines, financial news, RBI macro, cyber disclosures & business risks.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={manualSymbol}
            onChange={(e) => setManualSymbol(e.target.value)}
            className="rounded-xl border border-slate-800 bg-[#070C17] px-3 py-2 text-xs font-semibold text-white outline-none focus:border-cyan-500"
          >
            {SYMBOLS.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <button
            onClick={handleManualInvestigate}
            disabled={running}
            className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 px-4 py-2 text-xs font-semibold text-white shadow-lg shadow-cyan-500/20 hover:opacity-95 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            {running ? 'Running 7 Agents...' : 'Run Manual Investigation'}
          </button>
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-4">
        {/* Left List of Investigations */}
        <div className="space-y-2 rounded-2xl border border-slate-800 bg-[#0B1221] p-4 xl:col-span-1">
          <h2 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
            Saved Reports ({investigations.length})
          </h2>
          {investigations.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-800 p-4 text-center text-xs text-slate-500">
              No investigations yet. Run a manual investigation or launch a Demo Scenario.
            </div>
          ) : (
            <div className="space-y-2">
              {investigations.map((inv) => {
                const selected = activeInv?.id === inv.id
                return (
                  <button
                    key={inv.id}
                    onClick={() => {
                      setActiveInv(inv)
                      setSelectedInvestigationId(inv.id)
                    }}
                    className={`w-full rounded-xl border p-3 text-left transition ${
                      selected
                        ? 'border-cyan-500/50 bg-cyan-500/10'
                        : 'border-slate-800 bg-[#070C17] hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-white">{inv.symbol}</span>
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-cyan-300">
                        {inv.trigger_type.replace('_', ' ')}
                      </span>
                    </div>
                    <div className="mt-1 truncate text-[11px] text-slate-400">{inv.company_name}</div>
                    <div className="mt-1.5 flex justify-between text-[10px] text-slate-500">
                      <span>{inv.confidence_level} conf.</span>
                      <span>{new Date(inv.created_at).toLocaleTimeString('en-IN')}</span>
                    </div>
                  </button>
                )
              })}
            </div>
          )}
        </div>

        {/* Right Full Structured Report */}
        <div className="space-y-5 xl:col-span-3">
          {!activeInv ? (
            <div className="rounded-2xl border border-dashed border-slate-800 bg-[#0B1221] p-12 text-center text-sm text-slate-400">
              Select or run an investigation to inspect the 7-agent evidence trace and structured intelligence report.
            </div>
          ) : (
            <>
              {/* Report Header */}
              <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-md bg-cyan-500/15 px-2.5 py-0.5 text-xs font-bold text-cyan-300">
                        {activeInv.symbol}
                      </span>
                      <span className="rounded-md bg-violet-500/15 px-2.5 py-0.5 text-xs font-medium text-violet-300">
                        {activeInv.sector}
                      </span>
                      <span className="rounded-md bg-slate-800 px-2.5 py-0.5 text-[11px] text-slate-300">
                        Mode: {activeInv.data_mode.replace('_', ' ').toUpperCase()}
                      </span>
                      <span className="rounded-md bg-slate-800 px-2.5 py-0.5 text-[11px] text-slate-300">
                        Synthesis: {activeInv.llm_mode}
                      </span>
                    </div>
                    <h2 className="mt-2 text-lg font-bold text-white">{activeInv.company_name} — Investigation Report</h2>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      onClick={() => setBeginnerView((v) => !v)}
                      className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                        beginnerView
                          ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-300'
                          : 'border-slate-700 text-slate-300'
                      }`}
                    >
                      {beginnerView ? 'Beginner Summary: ON' : 'Beginner Summary: OFF'}
                    </button>
                    <button
                      onClick={() => {
                        setSelectedSymbol(activeInv.symbol)
                        setActiveTab('assistant')
                      }}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600/20 px-3 py-1.5 text-xs font-semibold text-blue-300 ring-1 ring-blue-500/30 hover:bg-blue-600/30"
                    >
                      <Bot className="h-3.5 w-3.5" />
                      Ask AI Follow-up
                    </button>
                  </div>
                </div>

                {beginnerView && (
                  <div className="mt-4 rounded-xl border border-cyan-500/30 bg-cyan-500/5 p-3.5 text-xs leading-relaxed text-cyan-100">
                    <div className="mb-1 flex items-center gap-1.5 font-semibold text-cyan-300">
                      <Sparkles className="h-3.5 w-3.5" />
                      Beginner-Friendly Explanation
                    </div>
                    {activeInv.report.beginner_summary}
                  </div>
                )}

                <div className="mt-4 grid gap-4 md:grid-cols-2">
                  <div className="rounded-xl border border-slate-800 bg-[#070C17] p-3.5">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      What Happened?
                    </h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-200">{activeInv.report.what_happened}</p>
                  </div>
                  <div className="rounded-xl border border-slate-800 bg-[#070C17] p-3.5">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Why Was It Flagged?
                    </h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-amber-200">{activeInv.report.why_flagged}</p>
                  </div>
                </div>

                <div className="mt-4 rounded-xl border border-slate-800 bg-[#070C17] p-3.5">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Historical Baseline Behaviour
                  </h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
                    {activeInv.report.historical_behaviour}
                  </p>
                </div>
              </div>

              {/* Verified Facts vs AI Hypotheses */}
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-2xl border border-emerald-500/30 bg-[#0B1221] p-4">
                  <h3 className="flex items-center gap-2 text-sm font-semibold text-emerald-300">
                    <CheckCircle2 className="h-4 w-4" />
                    Verified Facts & Statistical Observations
                  </h3>
                  <ul className="mt-3 space-y-2 text-xs leading-relaxed text-slate-200">
                    {activeInv.report.verified_facts.map((fact, idx) => (
                      <li key={idx} className="flex gap-2">
                        <span className="text-emerald-400">•</span>
                        <span>{fact}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-2xl border border-violet-500/30 bg-[#0B1221] p-4">
                  <h3 className="flex items-center gap-2 text-sm font-semibold text-violet-300">
                    <HelpCircle className="h-4 w-4" />
                    AI Hypotheses (Non-Causal Context)
                  </h3>
                  <ul className="mt-3 space-y-2 text-xs leading-relaxed text-slate-200">
                    {activeInv.report.ai_hypotheses.map((hyp, idx) => (
                      <li key={idx} className="flex gap-2">
                        <span className="text-violet-400">•</span>
                        <span>{hyp}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Alternatives, Conflicts, Uncertainties */}
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-4">
                  <h3 className="text-sm font-semibold text-white">Alternative Explanations</h3>
                  <ul className="mt-2.5 space-y-2 text-xs text-slate-300">
                    {activeInv.report.alternative_explanations.map((alt, idx) => (
                      <li key={idx} className="flex gap-2">
                        <span className="text-cyan-400">→</span>
                        <span>{alt}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-2xl border border-amber-500/30 bg-[#0B1221] p-4">
                  <h3 className="flex items-center gap-2 text-sm font-semibold text-amber-300">
                    <AlertTriangle className="h-4 w-4" />
                    Conflicts & Remaining Uncertainties
                  </h3>
                  <ul className="mt-2.5 space-y-2 text-xs text-slate-300">
                    {activeInv.report.conflicting_or_missing_info.map((c, idx) => (
                      <li key={`c-${idx}`} className="flex gap-2">
                        <span className="text-amber-400">!</span>
                        <span>{c}</span>
                      </li>
                    ))}
                    {activeInv.report.uncertainties.map((u, idx) => (
                      <li key={`u-${idx}`} className="flex gap-2 text-slate-400">
                        <span>?</span>
                        <span>{u}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Multi-Agent Execution Trace */}
              <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
                <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
                  <Cpu className="h-4 w-4 text-cyan-400" />
                  7-Agent Orchestration Pipeline Trace (LangGraph)
                </h3>
                <div className="grid gap-3 md:grid-cols-2">
                  {activeInv.agent_traces.map((tr, idx) => (
                    <div key={idx} className="rounded-xl border border-slate-800 bg-[#070C17] p-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-cyan-300">{tr.agent_name}</span>
                        <span className="font-mono-num text-[10px] text-slate-500">
                          {tr.duration_ms}ms · {tr.evidence_count} ev
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-500">{tr.role}</div>
                      <p className="mt-1.5 text-xs text-slate-300">{tr.summary}</p>
                    </div>
                  ))}
                </div>
              </div>

              {/* Supporting Evidence Ledger */}
              <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
                <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
                  <ShieldCheck className="h-4 w-4 text-emerald-400" />
                  Evidence Ledger ({activeInv.report.supporting_evidence.length} items)
                </h3>
                <div className="space-y-2.5">
                  {activeInv.report.supporting_evidence.map((ev) => (
                    <div
                      key={ev.id}
                      className="rounded-xl border border-slate-800 bg-[#070C17] p-3 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-semibold text-slate-200">{ev.agent_name}</span>
                          <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-cyan-300">
                            {ev.claim_type.replace('_', ' ')}
                          </span>
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] uppercase ${
                              ev.credibility === 'unverified'
                                ? 'bg-rose-500/20 text-rose-300'
                                : 'bg-emerald-500/15 text-emerald-300'
                            }`}
                          >
                            {ev.credibility} credibility
                          </span>
                        </div>
                        {ev.source_url && (
                          <a
                            href={ev.source_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 text-[11px] text-cyan-400 hover:underline"
                          >
                            {ev.source_name}
                            <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </div>
                      <p className="mt-1.5 text-slate-300">{ev.summary}</p>
                    </div>
                  ))}
                </div>
                <p className="mt-4 rounded-lg border border-slate-800 bg-slate-900/50 p-3 text-[11px] text-slate-400">
                  {activeInv.report.responsible_ai_disclaimer}
                </p>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
