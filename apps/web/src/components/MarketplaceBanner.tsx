import type { HealthStatus } from '../types'

export function MarketplaceBanner({ health }: { health: HealthStatus | null }) {
  if (!health || health.marketplace === 'ok') return null

  const label =
    health.marketplace === 'unavailable'
      ? 'Marketplace unavailable'
      : 'Marketplace degraded'

  return (
    <div
      data-testid="marketplace-banner"
      role="status"
      className="border-b border-[color-mix(in_oklab,var(--color-warn)_40%,var(--color-line))] bg-[var(--banner-warn-bg)] px-4 py-2.5 text-sm text-[var(--color-ink)] animate-fade"
    >
      <div className="mx-auto flex max-w-6xl flex-wrap items-baseline gap-x-3 gap-y-1">
        <strong className="font-semibold tracking-tight">{label}</strong>
        <span className="text-[var(--color-ink-soft)]">
          {health.message ??
            'GigSim/Upwork adapter is unreachable. You can still review drafts; send actions are blocked.'}
        </span>
      </div>
    </div>
  )
}
