import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api } from '../api/client'
import type { NavTab, PlatformStatus } from '../types'

export interface ToastMessage {
  id: string
  type: 'success' | 'error' | 'info'
  title: string
  detail?: string
}

interface AppContextValue {
  activeTab: NavTab
  setActiveTab: (tab: NavTab) => void
  selectedSymbol: string
  setSelectedSymbol: (symbol: string) => void
  selectedInvestigationId: string | null
  setSelectedInvestigationId: (id: string | null) => void
  activeScenarioId: string | undefined
  setActiveScenarioId: (id: string | undefined) => void
  platformStatus: PlatformStatus | null
  refreshStatus: () => Promise<void>
  toasts: ToastMessage[]
  pushToast: (toast: Omit<ToastMessage, 'id'>) => void
  dismissToast: (id: string) => void
  refreshCounter: number
  triggerGlobalRefresh: () => void
}

const AppContext = createContext<AppContextValue | null>(null)

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [activeTab, setActiveTab] = useState<NavTab>('overview')
  const [selectedSymbol, setSelectedSymbol] = useState<string>('HDFCBANK')
  const [selectedInvestigationId, setSelectedInvestigationId] = useState<string | null>(null)
  const [activeScenarioId, setActiveScenarioId] = useState<string | undefined>(undefined)
  const [platformStatus, setPlatformStatus] = useState<PlatformStatus | null>(null)
  const [toasts, setToasts] = useState<ToastMessage[]>([])
  const [refreshCounter, setRefreshCounter] = useState(0)

  const refreshStatus = useCallback(async () => {
    try {
      const st = await api.getPlatformStatus()
      setPlatformStatus(st)
    } catch {
      // handled gracefully in UI
    }
  }, [])

  useEffect(() => {
    refreshStatus()
  }, [refreshStatus, refreshCounter])

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }, [])

  const pushToast = useCallback(
    (toast: Omit<ToastMessage, 'id'>) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
      setToasts((prev) => [...prev.slice(-3), { ...toast, id }])
      setTimeout(() => dismissToast(id), 5000)
    },
    [dismissToast]
  )

  const triggerGlobalRefresh = useCallback(() => {
    setRefreshCounter((c) => c + 1)
  }, [])

  return (
    <AppContext.Provider
      value={{
        activeTab,
        setActiveTab,
        selectedSymbol,
        setSelectedSymbol,
        selectedInvestigationId,
        setSelectedInvestigationId,
        activeScenarioId,
        setActiveScenarioId,
        platformStatus,
        refreshStatus,
        toasts,
        pushToast,
        dismissToast,
        refreshCounter,
        triggerGlobalRefresh,
      }}
    >
      {children}
    </AppContext.Provider>
  )
}

export function useApp() {
  const ctx = useContext(AppContext)
  if (!ctx) throw new Error('useApp must be used inside AppProvider')
  return ctx
}
