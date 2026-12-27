import React, { useState } from 'react'
import {
  Activity,
  Bot,
  Briefcase,
  Building2,
  Eye,
  FileSearch,
  LayoutDashboard,
  LineChart,
  LogIn,
  LogOut,
  Menu,
  Newspaper,
  Play,
  Radar,
  Settings,
  ShieldAlert,
  User,
  X,
} from 'lucide-react'
import { useApp } from '../context/AppContext'
import { useAuth } from '../context/AuthContext'
import type { NavTab } from '../types'

const NAV_ITEMS: { id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'watchtower', label: 'Market Watchtower', icon: Radar },
  { id: 'investigations', label: 'Investigations', icon: FileSearch },
  { id: 'market', label: 'Market Intelligence', icon: LineChart },
  { id: 'news', label: 'News Intelligence', icon: Newspaper },
  { id: 'cyber', label: 'Cybersecurity Centre', icon: ShieldAlert },
  { id: 'business', label: 'Business Intelligence', icon: Building2 },
  { id: 'assistant', label: 'AI Assistant', icon: Bot },
  { id: 'portfolio', label: 'Portfolio Analysis', icon: Briefcase },
  { id: 'watchlists', label: 'Watchlists', icon: Eye },
  { id: 'settings', label: 'Settings', icon: Settings },
]

export function Layout({
  children,
  onQuickDemo,
  runningDemo,
}: {
  children: React.ReactNode
  onQuickDemo: () => void
  runningDemo: boolean
}) {
  const { activeTab, setActiveTab, platformStatus } = useApp()
  const { user, setAuthModalOpen, logout } = useAuth()
  const [mobileOpen, setMobileOpen] = useState(false)

  const SidebarContent = () => (
    <div className="flex h-full flex-col border-r border-slate-800/80 bg-[#070D1A]">
      <div className="flex items-center gap-3 border-b border-slate-800/80 px-5 py-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 via-cyan-500 to-violet-500 shadow-lg shadow-cyan-500/20">
          <Activity className="h-5 w-5 text-white" />
        </div>
        <div>
          <div className="text-sm font-bold tracking-wider text-white">MARKETPILOT</div>
          <div className="text-[10px] font-medium tracking-wide text-cyan-400">
            AI MARKET INTELLIGENCE
          </div>
        </div>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon
          const active = activeTab === item.id
          return (
            <button
              key={item.id}
              onClick={() => {
                setActiveTab(item.id)
                setMobileOpen(false)
              }}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-xs font-medium transition ${
                active
                  ? 'bg-gradient-to-r from-blue-600/25 to-cyan-500/15 text-cyan-300 ring-1 ring-cyan-500/30'
                  : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200'
              }`}
            >
              <Icon className={`h-4 w-4 shrink-0 ${active ? 'text-cyan-400' : 'text-slate-500'}`} />
              <span>{item.label}</span>
            </button>
          )
        })}
      </nav>

      <div className="border-t border-slate-800/80 p-3">
        <div className="rounded-xl border border-slate-800 bg-[#0B1221] p-3 text-[11px]">
          <div className="flex items-center justify-between text-slate-400">
            <span>AI Synthesis</span>
            <span className="font-mono-num text-violet-300">
              {platformStatus?.llm.configured ? platformStatus.llm.provider : 'Deterministic'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between text-slate-400">
            <span>Storage</span>
            <span className="font-mono-num text-cyan-300">
              {platformStatus?.database.supabase_configured ? 'Supabase' : 'Local SQLite'}
            </span>
          </div>
          <p className="mt-2 border-t border-slate-800 pt-2 text-[10px] leading-relaxed text-slate-500">
            Educational & analytical intelligence only. Not investment advice.
          </p>
        </div>
      </div>
    </div>
  )

  return (
    <div className="flex min-h-screen bg-[#060B16] text-slate-100">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">
        <div className="sticky top-0 h-screen">
          <SidebarContent />
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64">
            <SidebarContent />
          </div>
          <div className="flex-1 bg-black/70" onClick={() => setMobileOpen(false)}>
            <button
              onClick={() => setMobileOpen(false)}
              className="m-3 rounded-lg bg-slate-900 p-2 text-slate-300"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Command Header */}
        <header className="sticky top-0 z-30 flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 bg-[#060B16]/90 px-4 py-3 backdrop-blur-md lg:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-slate-800 p-2 text-slate-300 lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  NSE & BSE Watchtower
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                    platformStatus?.active_data_mode === 'live'
                      ? 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30'
                      : 'bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/30'
                  }`}
                >
                  {platformStatus?.active_data_mode === 'live'
                    ? 'Live / Delayed Mode'
                    : 'Demo / Historical Replay Mode'}
                </span>
              </div>
              <p className="hidden text-[11px] text-slate-500 sm:block">
                Beyond Market Monitoring. Into Market Intelligence.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              onClick={onQuickDemo}
              disabled={runningDemo}
              className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 px-3.5 py-2 text-xs font-semibold text-white shadow-lg shadow-cyan-500/15 transition hover:opacity-95 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" />
              {runningDemo ? 'Running 7-Agent Investigation...' : 'Run Demo Anomaly Workflow'}
            </button>

            {user ? (
              <div className="flex items-center gap-2 rounded-xl border border-slate-800 bg-[#0B1221] px-3 py-1.5 text-xs">
                <User className="h-3.5 w-3.5 text-cyan-400" />
                <span className="hidden max-w-[140px] truncate text-slate-200 sm:inline">
                  {user.full_name || user.email}
                </span>
                {user.email === 'analyst@marketpilot.in' ? (
                  <button
                    onClick={() => setAuthModalOpen(true)}
                    className="ml-1 inline-flex items-center gap-1 text-cyan-400 hover:text-cyan-300"
                    title="Sign in or register personal account"
                  >
                    <LogIn className="h-3.5 w-3.5" />
                  </button>
                ) : (
                  <button
                    onClick={logout}
                    className="ml-1 inline-flex items-center gap-1 text-slate-400 hover:text-rose-300"
                    title="Sign out"
                  >
                    <LogOut className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            ) : (
              <button
                onClick={() => setAuthModalOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-800 bg-[#0B1221] px-3 py-2 text-xs font-medium text-slate-200 hover:border-cyan-500/40"
              >
                <LogIn className="h-3.5 w-3.5 text-cyan-400" />
                Sign In
              </button>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6">{children}</main>
      </div>
    </div>
  )
}
