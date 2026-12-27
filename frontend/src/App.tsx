import { useState } from 'react'
import { api } from './api/client'
import { AuthModal } from './components/AuthModal'
import { Layout } from './components/Layout'
import { ToastContainer } from './components/ToastContainer'
import { AppProvider, useApp } from './context/AppContext'
import { AuthProvider } from './context/AuthContext'
import { AssistantPage } from './pages/AssistantPage'
import { BusinessIntelligencePage } from './pages/BusinessIntelligencePage'
import { CyberCentrePage } from './pages/CyberCentrePage'
import { InvestigationsPage } from './pages/InvestigationsPage'
import { MarketIntelligencePage } from './pages/MarketIntelligencePage'
import { NewsIntelligencePage } from './pages/NewsIntelligencePage'
import { OverviewPage } from './pages/OverviewPage'
import { PortfolioPage } from './pages/PortfolioPage'
import { SettingsPage } from './pages/SettingsPage'
import { WatchlistsPage } from './pages/WatchlistsPage'
import { WatchtowerPage } from './pages/WatchtowerPage'

function AppShell() {
  const {
    activeTab,
    setActiveTab,
    setActiveScenarioId,
    setSelectedInvestigationId,
    pushToast,
    triggerGlobalRefresh,
  } = useApp()
  const [runningDemo, setRunningDemo] = useState(false)

  const handleQuickDemo = async () => {
    setRunningDemo(true)
    try {
      const scenarioId = 'hdfcbank_nim_volume_shock'
      setActiveScenarioId(scenarioId)
      const res = await api.launchDemoScenario(scenarioId)
      pushToast({
        type: 'success',
        title: 'Demo Anomaly Workflow Complete',
        detail: `Detected ${res.anomalies_detected} anomaly and generated 7-agent investigation report.`,
      })
      if (res.investigations?.[0]) {
        setSelectedInvestigationId(res.investigations[0].id)
        setActiveTab('investigations')
      }
      triggerGlobalRefresh()
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Demo workflow failed',
        detail: err instanceof Error ? err.message : 'Ensure backend API is running on port 8000',
      })
    } finally {
      setRunningDemo(false)
    }
  }

  const renderPage = () => {
    switch (activeTab) {
      case 'overview':
        return <OverviewPage />
      case 'watchtower':
        return <WatchtowerPage />
      case 'investigations':
        return <InvestigationsPage />
      case 'market':
        return <MarketIntelligencePage />
      case 'news':
        return <NewsIntelligencePage />
      case 'cyber':
        return <CyberCentrePage />
      case 'business':
        return <BusinessIntelligencePage />
      case 'assistant':
        return <AssistantPage />
      case 'portfolio':
        return <PortfolioPage />
      case 'watchlists':
        return <WatchlistsPage />
      case 'settings':
        return <SettingsPage />
      default:
        return <OverviewPage />
    }
  }

  return (
    <>
      <Layout onQuickDemo={handleQuickDemo} runningDemo={runningDemo}>
        {renderPage()}
      </Layout>
      <AuthModal />
      <ToastContainer />
    </>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <AppProvider>
        <AppShell />
      </AppProvider>
    </AuthProvider>
  )
}
