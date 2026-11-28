import { useEffect, type ReactNode } from 'react'
import { Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './lib/auth'
import { ThemeProvider } from './lib/theme'
import { Layout } from './components/Layout'
import { LoadingState } from './components/LoadingState'
import { LoginPage } from './pages/LoginPage'
import { InboxPage } from './pages/InboxPage'
import { JobDetailPage } from './pages/JobDetailPage'
import { StudioPage } from './pages/StudioPage'
import { PipelinePage } from './pages/PipelinePage'
import { MessagesPage } from './pages/MessagesPage'
import { RunViewerPage } from './pages/RunViewerPage'
import { AnalyticsPage } from './pages/AnalyticsPage'
import { SettingsPage } from './pages/SettingsPage'

/** In-app navigate for e2e — hard page.goto remounts and clears in-memory login. */
function NavigateBridge() {
  const navigate = useNavigate()
  useEffect(() => {
    const w = window as Window & { __gigbidNavigate?: (to: string) => void }
    w.__gigbidNavigate = (to: string) => navigate(to)
    return () => {
      delete w.__gigbidNavigate
    }
  }, [navigate])
  return null
}

function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="min-h-screen bg-atmosphere flex items-center justify-center">
        <LoadingState />
      </div>
    )
  }
  if (!user) return <Navigate to="/" replace />
  if (!user.onboarded) return <Navigate to="/" replace />
  return children
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <NavigateBridge />
        <Routes>
          <Route path="/" element={<LoginPage />} />
          <Route
            element={
              <RequireAuth>
                <Layout />
              </RequireAuth>
            }
          >
            <Route path="/inbox" element={<InboxPage />} />
            <Route path="/jobs/:id" element={<JobDetailPage />} />
            <Route path="/studio/:id" element={<StudioPage />} />
            <Route path="/pipeline" element={<PipelinePage />} />
            <Route path="/messages" element={<MessagesPage />} />
            <Route path="/runs/:id" element={<RunViewerPage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </ThemeProvider>
  )
}
