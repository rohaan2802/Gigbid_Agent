import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { api, getAuthToken, wipeSession } from './api'
import type { OnboardingPayload, UserProfile } from '../types'

const USER_CACHE_KEY = 'gigbid_user'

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

function readCachedUser(): UserProfile | null {
  try {
    const raw = localStorage.getItem(USER_CACHE_KEY)
    if (!raw) return null
    return JSON.parse(raw) as UserProfile
  } catch {
    return null
  }
}

function writeCachedUser(user: UserProfile | null) {
  try {
    if (user) localStorage.setItem(USER_CACHE_KEY, JSON.stringify(user))
    else localStorage.removeItem(USER_CACHE_KEY)
  } catch {
    /* private mode */
  }
}

function normalizeUser(me: UserProfile): UserProfile {
  const persona = (me as { persona?: string }).persona
  return {
    ...me,
    id: me.id || (me as { freelancer_id?: string }).freelancer_id || 'user',
    persona_id:
      me.persona_id ||
      (persona === 'fullstack_web'
        ? 'fullstack'
        : persona === 'data_analyst'
          ? 'data_analyst'
          : 'ai_ml'),
    onboarded: me.onboarded !== false,
    hourly_rate_usd: me.hourly_rate_usd ?? 45,
    minimum_project_budget_usd: me.minimum_project_budget_usd ?? 200,
    weekly_connects_budget: me.weekly_connects_budget ?? 80,
    marketplace: me.marketplace || 'gigsim',
    display_name: me.display_name || me.email,
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUserState] = useState<UserProfile | null>(() => {
    // Instant restore on reload so we never flash sign-in when token exists
    if (typeof window === 'undefined') return null
    if (!getAuthToken()) return null
    const cached = readCachedUser()
    return cached?.onboarded !== false ? cached : null
  })
  const [loading, setLoading] = useState(() => Boolean(getAuthToken()) && !readCachedUser())

  const setUser = useCallback((next: UserProfile | null) => {
    setUserState(next)
    writeCachedUser(next)
  }, [])

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      const token = getAuthToken()
      if (!token) {
        if (!cancelled) {
          setUser(null)
          setLoading(false)
        }
        return
      }
      // If we already painted from cache, keep UI; refresh in background
      const hadCache = Boolean(readCachedUser())
      if (!hadCache) setLoading(true)

      let lastErr: unknown = null
      for (let attempt = 0; attempt < 3; attempt++) {
        try {
          const me = await api.me()
          if (cancelled) return
          if (me) {
            setUser(normalizeUser(me))
            setLoading(false)
            return
          }
          // Hard 401
          wipeSession()
          writeCachedUser(null)
          setUserState(null)
          setLoading(false)
          return
        } catch (err) {
          lastErr = err
          await new Promise((r) => setTimeout(r, 300 * (attempt + 1)))
        }
      }
      if (!cancelled) {
        // Network flake: keep cached user + token (no bounce to sign-in)
        if (!hadCache) console.warn('Session restore soft-failed; retry later', lastErr)
        setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [setUser])

  const login = useCallback(
    async (email: string, password: string) => {
      const { user: next } = await api.login(email, password)
      const normalized = normalizeUser(next)
      setUser(normalized)
      return normalized
    },
    [setUser],
  )

  const register = useCallback(
    async (email: string, password: string, displayName?: string) => {
      const { user: next } = await api.register(email, password, displayName)
      const normalized = normalizeUser(next)
      setUser(normalized)
      return normalized
    },
    [setUser],
  )

  const logout = useCallback(() => {
    wipeSession()
    writeCachedUser(null)
    setUserState(null)
  }, [])

  const completeOnboarding = useCallback(
    async (payload: OnboardingPayload) => {
      const next = await api.completeOnboarding(payload)
      const normalized = normalizeUser(next)
      setUser(normalized)
      return normalized
    },
    [setUser],
  )

  const value = useMemo(
    () => ({ user, loading, login, register, logout, completeOnboarding, setUser }),
    [user, loading, login, register, logout, completeOnboarding, setUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
