import { CheckCircle2, Cpu, Database, Radio, Settings } from 'lucide-react'
import { api } from '../api/client'
import { useApp } from '../context/AppContext'
import { useAuth } from '../context/AuthContext'

export function SettingsPage() {
  const { platformStatus, refreshStatus, pushToast, triggerGlobalRefresh } = useApp()
  const { user, setAuthModalOpen } = useAuth()

  const handleModeSwitch = async (mode: 'demo' | 'live') => {
    try {
      await api.setDataMode(mode)
      await refreshStatus()
      triggerGlobalRefresh()
      pushToast({
        type: 'success',
        title: `Switched to ${mode === 'live' ? 'Live / Delayed Feed' : 'Demo / Historical Replay'} Mode`,
        detail:
          mode === 'live'
            ? 'Yahoo Finance & public RSS will be queried with automatic historical fallback if unreachable.'
            : 'Using clearly-labelled historical Indian market scenarios and reference datasets.',
      })
    } catch {
      pushToast({ type: 'error', title: 'Failed to switch data mode' })
    }
  }

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
        <h1 className="flex items-center gap-2 text-lg font-bold text-white">
          <Settings className="h-5 w-5 text-cyan-400" />
          Platform Settings & Provider Diagnostics
        </h1>
        <p className="mt-1 text-xs text-slate-400">
          Control Demo vs Live/Delayed data mode, inspect LLM & Supabase status, and manage your analyst profile.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Data Mode Toggle */}
        <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
            <Radio className="h-4 w-4 text-cyan-400" />
            Data Provider Mode
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            MarketPilot never presents simulated or historical data as live prices. Switch modes transparently below:
          </p>

          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <button
              onClick={() => handleModeSwitch('demo')}
              className={`rounded-xl border p-4 text-left transition ${
                platformStatus?.active_data_mode === 'demo'
                  ? 'border-amber-500/60 bg-amber-500/10'
                  : 'border-slate-800 bg-[#070C17] hover:border-slate-700'
              }`}
            >
              <div className="text-xs font-bold text-amber-300">DEMO / HISTORICAL REPLAY</div>
              <p className="mt-1 text-[11px] text-slate-400">
                Uses documented historical Indian market scenarios & baseline series offline without external API dependencies.
              </p>
            </button>

            <button
              onClick={() => handleModeSwitch('live')}
              className={`rounded-xl border p-4 text-left transition ${
                platformStatus?.active_data_mode === 'live'
                  ? 'border-emerald-500/60 bg-emerald-500/10'
                  : 'border-slate-800 bg-[#070C17] hover:border-slate-700'
              }`}
            >
              <div className="text-xs font-bold text-emerald-300">LIVE / DELAYED FEEDS</div>
              <p className="mt-1 text-[11px] text-slate-400">
                Queries Yahoo Finance (.NS / ^NSEI / ^BSESN) & Indian financial RSS feeds, falling back gracefully if offline.
              </p>
            </button>
          </div>
        </div>

        {/* AI & Database Stack Status */}
        <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
            <Cpu className="h-4 w-4 text-violet-400" />
            AI & Infrastructure Status
          </h2>
          {platformStatus && (
            <div className="mt-4 space-y-2.5 text-xs">
              <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-[#070C17] p-3">
                <span className="text-slate-400">LLM Synthesis Engine</span>
                <span className="inline-flex items-center gap-1.5 font-mono-num text-cyan-300">
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                  {platformStatus.llm.mode_label}
                </span>
              </div>
              <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-[#070C17] p-3">
                <span className="text-slate-400">Database & Auth Backend</span>
                <span className="inline-flex items-center gap-1.5 font-mono-num text-cyan-300">
                  <Database className="h-3.5 w-3.5 text-violet-400" />
                  {platformStatus.database.active_backend}
                </span>
              </div>
              {Object.entries(platformStatus.providers).map(([k, v]) => (
                <div
                  key={k}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-[#070C17] p-3"
                >
                  <span className="capitalize text-slate-400">{k.replaceAll('_', ' ')}</span>
                  <span className="text-slate-200">{v}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* User Account Summary */}
      <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-sm font-semibold text-white">Active Analyst Profile</h2>
            {user ? (
              <p className="mt-1 text-xs text-slate-400">
                Signed in as <strong className="text-slate-200">{user.full_name || user.email}</strong> ({user.email}) · Role:{' '}
                <span className="text-cyan-300">{user.role}</span> · Auth Mode: {user.auth_mode}
              </p>
            ) : (
              <p className="mt-1 text-xs text-slate-400">Not signed in.</p>
            )}
          </div>
          <button
            onClick={() => setAuthModalOpen(true)}
            className="rounded-xl border border-cyan-500/40 bg-cyan-500/10 px-4 py-2 text-xs font-semibold text-cyan-300 hover:bg-cyan-500/20"
          >
            Switch Account / Register
          </button>
        </div>
      </div>
    </div>
  )
}
