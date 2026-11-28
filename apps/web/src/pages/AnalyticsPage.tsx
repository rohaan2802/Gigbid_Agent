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
    <div className="animate-rise w-full max-w-full space-y-6 sm:space-y-8">
      <header>
        <h1 className="font-display text-2xl text-[var(--color-ink)] sm:text-3xl">Analytics</h1>
        <p className="mt-1 text-sm leading-relaxed text-[var(--color-muted)]">
          Bid health from local runs + pipeline (refreshes when you open this page — not a live
          websocket).
        </p>
      </header>

      <section className="grid grid-cols-1 gap-4 min-[420px]:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Reply rate', value: formatPct(data.reply_rate, 0) },
          { label: 'Hire rate', value: formatPct(data.hire_rate, 0) },
          {
            label: 'Connects spent',
            value: `${data.connects_spent} / ${data.connects_budget}`,
          },
          { label: 'p95 latency', value: `${(data.latency_p95_ms / 1000).toFixed(1)}s` },
        ].map((m) => (
          <div
            key={m.label}
            className="min-w-0 border-t-2 border-[var(--color-teal)] pt-3"
          >
            <p className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
              {m.label}
            </p>
            <p className="mt-1 break-words font-display text-2xl text-[var(--color-ink)] sm:text-3xl">
              {m.value}
            </p>
          </div>
        ))}
      </section>

      <section className="grid grid-cols-1 gap-8 lg:grid-cols-2">
        <div className="min-w-0">
          <h2 className="font-display text-xl">By category</h2>
          <p className="mt-1 text-xs text-[var(--color-muted)] sm:hidden">
            Swipe sideways to see all columns →
          </p>
          <div className="table-scroll mt-3 -mx-1 overflow-x-auto overscroll-x-contain px-1 pb-1 touch-pan-x">
            <table className="w-full min-w-[28rem] border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--color-line)] text-xs uppercase tracking-wide text-[var(--color-muted)]">
                  <th className="whitespace-nowrap py-2 pr-4 font-semibold">Category</th>
                  <th className="whitespace-nowrap py-2 pr-4 font-semibold">Reply</th>
                  <th className="whitespace-nowrap py-2 pr-4 font-semibold">Hire</th>
                  <th className="whitespace-nowrap py-2 font-semibold">n</th>
                </tr>
              </thead>
              <tbody>
                {data.by_category.map((row) => (
                  <tr key={row.category} className="border-b border-[var(--color-line)]">
                    <td className="max-w-[12rem] py-2.5 pr-4 break-words sm:max-w-none">
                      {row.category}
                    </td>
                    <td className="whitespace-nowrap py-2.5 pr-4">{formatPct(row.reply_rate)}</td>
                    <td className="whitespace-nowrap py-2.5 pr-4">{formatPct(row.hire_rate)}</td>
                    <td className="whitespace-nowrap py-2.5">{row.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="min-w-0">
          <h2 className="font-display text-xl">Cost & rejections</h2>
          <dl className="mt-3 space-y-2 text-sm">
            <div className="flex justify-between gap-4 border-b border-[var(--color-line)] py-2">
              <dt className="min-w-0 shrink text-[var(--color-muted)]">Cost / proposal</dt>
              <dd className="shrink-0 font-semibold">{formatUsd(data.cost_per_proposal_usd)}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-[var(--color-line)] py-2">
              <dt className="min-w-0 shrink text-[var(--color-muted)]">Cost / job analysed</dt>
              <dd className="shrink-0 font-semibold">{formatUsd(data.cost_per_job_usd)}</dd>
            </div>
          </dl>
          <h3 className="mt-6 text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
            Top rejection reasons
          </h3>
          <ul className="mt-2 space-y-2">
            {data.top_rejection_reasons.map((r) => (
              <li
                key={r.reason}
                className="flex items-start justify-between gap-3 border-b border-[var(--color-line)] py-2 text-sm last:border-0"
              >
                <span className="min-w-0 flex-1 break-words">{r.reason}</span>
                <span className="shrink-0 font-semibold text-[var(--color-ink)]">{r.count}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  )
}
