import { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { api, isMockMode } from '../lib/api'
import { useAuth } from '../lib/auth'
import type { HealthStatus } from '../types'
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

  return (
    <div className="min-h-screen bg-atmosphere">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:bg-[var(--color-surface)] focus:px-3 focus:py-2"
      >
        Skip to content
      </a>

      <MarketplaceBanner health={health} />

      <header className="border-b border-[var(--color-line)] bg-[color-mix(in_oklab,var(--color-surface)_88%,transparent)] backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
          <div className="flex items-center gap-6">
            <NavLink
              to="/inbox"
              className="font-display text-xl tracking-tight text-[var(--color-teal-deep)] transition hover:text-[var(--color-teal)]"
            >
              GigBid
            </NavLink>
            <nav className="hidden md:flex items-center gap-1" aria-label="Primary">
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

          <div className="flex items-center gap-2 sm:gap-3">
            <ThemeToggle />
            <span className="hidden sm:inline text-sm text-[var(--color-muted)]">
              {user?.display_name ?? user?.email}
            </span>
            <button
              type="button"
              className="md:hidden rounded-md border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-1.5 text-sm hover:border-[var(--color-teal)] hover:bg-[var(--color-surface-hover)]"
              aria-expanded={menuOpen}
              aria-controls="mobile-nav"
              onClick={() => setMenuOpen((v) => !v)}
            >
              Menu
            </button>
            <button
              type="button"
              onClick={() => {
                logout()
                navigate('/', { replace: true })
              }}
              className="btn-ghost rounded-md px-2 py-1.5 text-sm font-medium"
            >
              Sign out
            </button>
          </div>
        </div>

        {menuOpen ? (
          <nav
            id="mobile-nav"
            className="border-t border-[var(--color-line)] px-4 py-2 md:hidden"
            aria-label="Mobile"
          >
            {nav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMenuOpen(false)}
                className="block py-2 text-sm font-medium text-[var(--color-ink-soft)]"
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        ) : null}
      </header>

      <main id="main" className="mx-auto max-w-6xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  )
}
