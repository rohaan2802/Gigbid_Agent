import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { formatPct, formatUsd } from '../lib/format'
import type { AnalyticsSummary } from '../types'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'

export function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const summary = await api.getAnalytics()
        if (!cancelled) setData(summary)
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load analytics')
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  if (loading) return <LoadingState label="Loading analytics…" />
  if (error) return <ErrorState detail={error} />
  if (!data) return <ErrorState title="No analytics yet" />

  return (
    <div className="animate-rise space-y-8">
      <header>
        <h1 className="font-display text-3xl text-[var(--color-ink)]">Analytics</h1>
        <p className="mt-1 text-sm text-[var(--color-muted)]">
          Bid health from local runs + pipeline (refreshes when you open this page — not a live websocket).
        </p>
      </header>

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Reply rate', value: formatPct(data.reply_rate, 0) },
          { label: 'Hire rate', value: formatPct(data.hire_rate, 0) },
          {
            label: 'Connects spent',
            value: `${data.connects_spent} / ${data.connects_budget}`,
          },
          { label: 'p95 latency', value: `${(data.latency_p95_ms / 1000).toFixed(1)}s` },
        ].map((m) => (
          <div key={m.label} className="border-t-2 border-[var(--color-teal)] pt-3">
            <p className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
              {m.label}
            </p>
            <p className="mt-1 font-display text-3xl text-[var(--color-ink)]">{m.value}</p>
          </div>
        ))}
      </section>

      <section className="grid gap-8 lg:grid-cols-2">
        <div>
          <h2 className="font-display text-xl">By category</h2>
          <table className="mt-3 w-full text-left text-sm">
            <thead>
              <tr className="border-b border-[var(--color-line)] text-xs uppercase tracking-wide text-[var(--color-muted)]">
                <th className="py-2 font-semibold">Category</th>
                <th className="py-2 font-semibold">Reply</th>
                <th className="py-2 font-semibold">Hire</th>
                <th className="py-2 font-semibold">n</th>
              </tr>
            </thead>
            <tbody>
              {data.by_category.map((row) => (
                <tr key={row.category} className="border-b border-[var(--color-line)]">
                  <td className="py-2">{row.category}</td>
                  <td className="py-2">{formatPct(row.reply_rate)}</td>
                  <td className="py-2">{formatPct(row.hire_rate)}</td>
                  <td className="py-2">{row.count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div>
          <h2 className="font-display text-xl">Cost & rejections</h2>
          <dl className="mt-3 space-y-2 text-sm">
            <div className="flex justify-between gap-4 border-b border-[var(--color-line)] py-2">
              <dt className="text-[var(--color-muted)]">Cost / proposal</dt>
              <dd className="font-semibold">{formatUsd(data.cost_per_proposal_usd)}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-[var(--color-line)] py-2">
              <dt className="text-[var(--color-muted)]">Cost / job analysed</dt>
              <dd className="font-semibold">{formatUsd(data.cost_per_job_usd)}</dd>
            </div>
          </dl>
          <h3 className="mt-6 text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
            Top rejection reasons
          </h3>
          <ul className="mt-2 space-y-2">
            {data.top_rejection_reasons.map((r) => (
              <li key={r.reason} className="flex justify-between gap-4 text-sm">
                <span>{r.reason}</span>
                <span className="font-semibold text-[var(--color-ink)]">{r.count}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  )
}
