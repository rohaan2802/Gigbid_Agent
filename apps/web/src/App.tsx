import { useEffect, type ReactNode } from 'react'
import { Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './lib/auth'
import { ThemeProvider } from './lib/theme'
import { ErrorBoundary } from './components/ErrorBoundary'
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
        <LoadingState label="Restoring session…" />
      </div>
    )
  }
  if (!user) return <Navigate to="/" replace />
  if (!user.onboarded) return <Navigate to="/" replace />
  return <>{children}</>
}

/** Unknown paths: logged-in → inbox; else → sign-in (never wipe a good session). */
function FallbackRoute() {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="min-h-screen bg-atmosphere flex items-center justify-center">
        <LoadingState label="Loading…" />
      </div>
    )
  }
  if (user?.onboarded) return <Navigate to="/inbox" replace />
  return <Navigate to="/" replace />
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
            <Route
              path="/inbox"
              element={
                <ErrorBoundary label="Inbox">
                  <InboxPage />
                </ErrorBoundary>
              }
            />
            <Route
              path="/jobs/:id"
              element={
                <ErrorBoundary label="Job">
                  <JobDetailPage />
                </ErrorBoundary>
              }
            />
            <Route
              path="/studio/:id"
              element={
                <ErrorBoundary label="Studio">
                  <StudioPage />
                </ErrorBoundary>
              }
            />
            <Route
              path="/pipeline"
              element={
                <ErrorBoundary label="Pipeline">
                  <PipelinePage />
                </ErrorBoundary>
              }
            />
            <Route
              path="/messages"
              element={
                <ErrorBoundary label="Messages">
                  <MessagesPage />
                </ErrorBoundary>
              }
            />
            <Route
              path="/runs/:id"
              element={
                <ErrorBoundary label="Run viewer">
                  <RunViewerPage />
                </ErrorBoundary>
              }
            />
            <Route
              path="/analytics"
              element={
                <ErrorBoundary label="Analytics">
                  <AnalyticsPage />
                </ErrorBoundary>
              }
            />
            <Route
              path="/settings"
              element={
                <ErrorBoundary label="Settings">
                  <SettingsPage />
                </ErrorBoundary>
              }
            />
          </Route>
          <Route path="*" element={<FallbackRoute />} />
        </Routes>
      </AuthProvider>
    </ThemeProvider>
  )
}
