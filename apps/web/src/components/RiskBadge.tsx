import type { RiskLevel } from '../types'
import { riskLabel } from '../lib/format'

const styles: Record<RiskLevel, string> = {
  low: 'text-[var(--color-ok)] border-[color-mix(in_oklab,var(--color-ok)_35%,var(--color-line))]',
  medium: 'text-[var(--color-warn)] border-[color-mix(in_oklab,var(--color-warn)_40%,var(--color-line))]',
  high: 'text-[var(--color-danger)] border-[color-mix(in_oklab,var(--color-danger)_40%,var(--color-line))]',
  critical:
    'text-[var(--color-danger)] border-[var(--color-danger)] bg-[color-mix(in_oklab,var(--color-danger)_16%,var(--color-surface))]',
}

export function RiskBadge({ level, flags }: { level: RiskLevel; flags?: string[] }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 border px-2 py-0.5 text-xs font-semibold tracking-wide ${styles[level]}`}
      title={flags?.length ? flags.join(', ') : riskLabel(level)}
    >
      Risk · {riskLabel(level)}
    </span>
  )
}
