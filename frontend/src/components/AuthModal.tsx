import React, { useState } from 'react'
import { Lock, ShieldCheck, X } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useApp } from '../context/AppContext'

export function AuthModal() {
  const { authModalOpen, setAuthModalOpen, login, register } = useAuth()
  const { pushToast } = useApp()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('analyst@marketpilot.in')
  const [password, setPassword] = useState('MarketPilot@2026')
  const [fullName, setFullName] = useState('')
  const [role, setRole] = useState('retail_investor')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!authModalOpen) return null

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      if (mode === 'login') {
        await login(email, password)
        pushToast({ type: 'success', title: 'Signed in to MarketPilot' })
      } else {
        await register(email, password, fullName, role)
        pushToast({ type: 'success', title: 'Account created & signed in' })
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-[#0B1221] p-6 shadow-2xl">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-cyan-500/15 text-cyan-400">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-white">
                {mode === 'login' ? 'Sign In to MarketPilot' : 'Create Analyst Account'}
              </h3>
              <p className="text-xs text-slate-400">
                Persist watchlists, alerts & portfolio risk profiles
              </p>
            </div>
          </div>
          <button
            onClick={() => setAuthModalOpen(false)}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 flex rounded-lg border border-slate-800 bg-[#070C17] p-1 text-xs">
          <button
            type="button"
            onClick={() => {
              setMode('login')
              setError(null)
            }}
            className={`flex-1 rounded-md py-1.5 font-medium transition ${
              mode === 'login' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('register')
              setEmail('')
              setPassword('')
              setError(null)
            }}
            className={`flex-1 rounded-md py-1.5 font-medium transition ${
              mode === 'register' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Register
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-3">
          {mode === 'register' && (
            <>
              <div>
                <label className="mb-1 block text-xs text-slate-400">Full Name</label>
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Priya Nair"
                  className="w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 text-sm text-white outline-none focus:border-cyan-500"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-400">Profile Role</label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 text-sm text-white outline-none focus:border-cyan-500"
                >
                  <option value="student">Student / Learner</option>
                  <option value="retail_investor">Retail Investor</option>
                  <option value="researcher">Independent Researcher</option>
                  <option value="analyst">Business / Market Analyst</option>
                </select>
              </div>
            </>
          )}

          <div>
            <label className="mb-1 block text-xs text-slate-400">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 text-sm text-white outline-none focus:border-cyan-500"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs text-slate-400">Password</label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-slate-800 bg-[#070C17] px-3 py-2 text-sm text-white outline-none focus:border-cyan-500"
            />
          </div>

          {error && (
            <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
              {error}
            </div>
          )}

          {mode === 'login' && (
            <div className="rounded-lg border border-slate-800 bg-slate-900/50 px-3 py-2 text-[11px] text-slate-400">
              Built-in Demo Credentials pre-filled: <span className="text-cyan-300">analyst@marketpilot.in</span> /{' '}
              <span className="text-cyan-300">MarketPilot@2026</span>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-gradient-to-r from-blue-600 to-cyan-500 py-2.5 text-sm font-semibold text-white transition hover:opacity-95 disabled:opacity-50"
          >
            <Lock className="h-4 w-4" />
            {submitting ? 'Authenticating...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>
      </div>
    </div>
  )
}
