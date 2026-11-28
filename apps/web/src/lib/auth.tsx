import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { api, wipeSession } from './api'
import type { OnboardingPayload, UserProfile } from '../types'

interface AuthContextValue {
  user: UserProfile | null
  loading: boolean
  login: (email: string, password: string) => Promise<UserProfile>
  register: (email: string, password: string, displayName?: string) => Promise<UserProfile>
  logout: () => void
  completeOnboarding: (payload: OnboardingPayload) => Promise<UserProfile>
  setUser: (user: UserProfile | null) => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null)
  // Never restore from disk — login is always the first screen on load
  const [loading] = useState(false)

  const login = useCallback(async (email: string, password: string) => {
    const { user: next } = await api.login(email, password)
    setUser(next)
    return next
  }, [])

  const register = useCallback(async (email: string, password: string, displayName?: string) => {
    const { user: next } = await api.register(email, password, displayName)
    setUser(next)
    return next
  }, [])

  const logout = useCallback(() => {
    wipeSession()
    setUser(null)
  }, [])

  const completeOnboarding = useCallback(async (payload: OnboardingPayload) => {
    const next = await api.completeOnboarding(payload)
    setUser(next)
    return next
  }, [])

  const value = useMemo(
    () => ({ user, loading, login, register, logout, completeOnboarding, setUser }),
    [user, loading, login, register, logout, completeOnboarding],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
