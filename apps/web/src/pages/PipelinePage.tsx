import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api'
import { formatUsd } from '../lib/format'
import type { PipelineCard, PipelineStage } from '../types'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'

const stages: PipelineStage[] = [
  'drafted',
  'submitted',
  'viewed',
  'replied',
  'interview',
  'hired',
  'lost',
]

export function PipelinePage() {
  const [cards, setCards] = useState<PipelineCard[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const data = await api.listPipeline()
        if (!cancelled) setCards(data)
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load pipeline')
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  const byStage = useMemo(() => {
    const map: Record<PipelineStage, PipelineCard[]> = {
      drafted: [],
      submitted: [],
      viewed: [],
      replied: [],
      interview: [],
      hired: [],
      lost: [],
    }
    for (const c of cards) map[c.stage].push(c)
    return map
  }, [cards])

  if (loading) return <LoadingState label="Loading pipeline…" />
  if (error) return <ErrorState detail={error} />

  return (
    <div className="animate-rise">
      <header>
        <h1 className="font-display text-3xl text-[var(--color-ink)]">Pipeline</h1>
        <p className="mt-1 text-sm text-[var(--color-muted)]">
          Kanban updated from marketplace events
        </p>
      </header>

      {cards.length === 0 ? (
        <EmptyState title="Pipeline is empty" detail="Approved proposals will land in Drafted." />
      ) : (
        <div className="mt-6 flex gap-3 overflow-x-auto pb-4">
          {stages.map((stage) => (
            <section
              key={stage}
              aria-label={stage}
              className="min-w-[14rem] flex-1 border border-[var(--color-line)] bg-[var(--color-surface-muted)]"
            >
              <h2 className="border-b border-[var(--color-line)] px-3 py-2 text-xs font-semibold uppercase tracking-[0.14em] text-[var(--color-muted)]">
                {stage} · {byStage[stage].length}
              </h2>
              <ul className="space-y-2 p-2">
                {byStage[stage].map((card) => (
                  <li key={card.id}>
                    <Link
                      to={`/jobs/${card.job_id}`}
                      className="block border border-transparent bg-[var(--color-surface)] p-3 transition hover:border-[var(--color-teal)]"
                    >
                      <p className="text-sm font-semibold text-[var(--color-ink)]">{card.title}</p>
                      <p className="mt-1 text-xs text-[var(--color-muted)]">{card.client_name}</p>
                      <p className="mt-2 text-xs text-[var(--color-ink-soft)]">
                        {formatUsd(card.amount_usd)} · fit {(card.fit_score * 100).toFixed(0)}%
                      </p>
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      )}
    </div>
  )
}
