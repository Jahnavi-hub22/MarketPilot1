import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react'
import { useApp } from '../context/AppContext'

export function ToastContainer() {
  const { toasts, dismissToast } = useApp()

  if (toasts.length === 0) return null

  return (
    <div className="fixed bottom-4 right-4 z-50 flex w-80 flex-col gap-2">
      {toasts.map((t) => {
        const Icon = t.type === 'success' ? CheckCircle2 : t.type === 'error' ? AlertCircle : Info
        const ring =
          t.type === 'success'
            ? 'border-emerald-500/40 bg-[#0B1628]'
            : t.type === 'error'
              ? 'border-rose-500/40 bg-[#1B0E17]'
              : 'border-cyan-500/40 bg-[#0B1426]'
        const iconColor =
          t.type === 'success'
            ? 'text-emerald-400'
            : t.type === 'error'
              ? 'text-rose-400'
              : 'text-cyan-400'

        return (
          <div
            key={t.id}
            className={`flex items-start gap-2.5 rounded-xl border p-3 shadow-2xl backdrop-blur ${ring}`}
          >
            <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${iconColor}`} />
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold text-slate-100">{t.title}</p>
              {t.detail && <p className="mt-0.5 text-[11px] text-slate-400">{t.detail}</p>}
            </div>
            <button
              onClick={() => dismissToast(t.id)}
              className="rounded p-0.5 text-slate-500 hover:text-slate-300"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        )
      })}
    </div>
  )
}
