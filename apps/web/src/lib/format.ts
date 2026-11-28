export function formatPct(n: number, digits = 0): string {
  return `${(n * 100).toFixed(digits)}%`
}

export function formatUsd(n: number | null | undefined): string {
  if (n == null) return '—'
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(n)
}

export function formatDate(iso: string): string {
  try {
    return new Intl.DateTimeFormat('en-US', {
      month: 'short',
      day: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
    }).format(new Date(iso))
  } catch {
    return iso
  }
}

export function riskLabel(level: string): string {
  return level.charAt(0).toUpperCase() + level.slice(1)
}
