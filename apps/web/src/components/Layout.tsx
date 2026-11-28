import { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { api, isMockMode } from '../lib/api'
import { useAuth } from '../lib/auth'
import type { HealthStatus } from '../types'
import { BackToTop } from './BackToTop'
import { MarketplaceBanner } from './MarketplaceBanner'
import { ThemeToggle } from './ThemeToggle'

const nav = [
  { to: '/inbox', label: 'Inbox' },
  { to: '/pipeline', label: 'Pipeline' },
  { to: '/messages', label: 'Messages' },
  { to: '/analytics', label: 'Analytics' },
  { to: '/settings', label: 'Settings' },
]

export function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    let cancelled = false
    api.health().then((h) => {
      if (!cancelled) {
        // Forced mocks or offline fallback should always surface the degraded banner
        if (import.meta.env.VITE_USE_MOCKS === 'true' || isMockMode()) {
          setHealth({
            api: 'ok',
            marketplace: 'unavailable',
            message:
              h.message ||
              'Marketplace unavailable — API offline; showing local fixtures. Send actions remain gated.',
          })
        } else {
          setHealth(h)
        }
      }
    })
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    function onResize() {
      if (window.matchMedia('(min-width: 768px)').matches) setMenuOpen(false)
    }
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

  return (
    <div className="app-shell min-h-screen bg-atmosphere">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:bg-[var(--color-surface)] focus:px-3 focus:py-2"
      >
        Skip to content
      </a>

      <MarketplaceBanner health={health} />

      <header className="sticky top-0 z-40 border-b border-[var(--color-line)] bg-[color-mix(in_oklab,var(--color-surface)_92%,transparent)] backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-2 px-3 py-2.5 sm:gap-4 sm:px-4 sm:py-3">
          <div className="flex min-w-0 items-center gap-3 sm:gap-6">
            <NavLink
              to="/inbox"
              className="shrink-0 font-display text-lg tracking-tight text-[var(--color-teal-deep)] transition hover:text-[var(--color-teal)] sm:text-xl"
              onClick={() => setMenuOpen(false)}
            >
              GigBid
            </NavLink>
            <nav className="hidden items-center gap-1 md:flex" aria-label="Primary">
              {nav.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `rounded-md px-3 py-1.5 text-sm font-medium transition ${
                      isActive
                        ? 'bg-[var(--nav-active-bg)] text-[var(--color-teal-deep)] shadow-[inset_0_-2px_0_var(--color-teal)]'
                        : 'text-[var(--color-ink-soft)] hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-teal)]'
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
          </div>

          <div className="flex shrink-0 items-center gap-1.5 sm:gap-3">
            <ThemeToggle />
            <span className="hidden max-w-[10rem] truncate text-sm text-[var(--color-muted)] lg:inline">
              {user?.display_name ?? user?.email}
            </span>
            <button
              type="button"
              className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-md border border-[var(--color-line)] bg-[var(--color-surface)] px-2.5 text-sm font-semibold hover:border-[var(--color-teal)] hover:bg-[var(--color-surface-hover)] md:hidden"
              aria-expanded={menuOpen}
              aria-controls="mobile-nav"
              aria-label={menuOpen ? 'Close menu' : 'Open menu'}
              onClick={() => setMenuOpen((v) => !v)}
            >
              {menuOpen ? (
                <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2.4" aria-hidden="true">
                  <path d="M6 6l12 12M18 6L6 18" strokeLinecap="round" />
                </svg>
              ) : (
                <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2.4" aria-hidden="true">
                  <path d="M4 7h16M4 12h16M4 17h16" strokeLinecap="round" />
                </svg>
              )}
            </button>
            <button
              type="button"
              onClick={() => {
                logout()
                navigate('/', { replace: true })
              }}
              className="btn-ghost min-h-11 rounded-md px-2 py-1.5 text-sm font-medium sm:px-3"
            >
              Sign out
            </button>
          </div>
        </div>

        {menuOpen ? (
          <nav
            id="mobile-nav"
            className="max-h-[min(70dvh,28rem)] overflow-y-auto border-t border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2 md:hidden"
            aria-label="Mobile"
          >
            {nav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMenuOpen(false)}
                className={({ isActive }) =>
                  `mb-1 block rounded-lg px-3 py-3 text-base font-semibold ${
                    isActive
                      ? 'bg-[var(--nav-active-bg)] text-[var(--color-teal-deep)]'
                      : 'text-[var(--color-ink-soft)] hover:bg-[var(--color-surface-hover)]'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
            <p className="mt-1 truncate border-t border-[var(--color-line)] px-3 py-3 text-sm text-[var(--color-muted)] lg:hidden">
              {user?.display_name ?? user?.email}
            </p>
          </nav>
        ) : null}
      </header>

      <main id="main" className="mx-auto w-full max-w-6xl px-3 py-5 sm:px-4 sm:py-8">
        <Outlet />
      </main>

      <BackToTop />
    </div>
  )
}
