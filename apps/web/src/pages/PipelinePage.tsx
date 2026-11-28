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

function riskClass(level?: string) {
  const l = (level || '').toLowerCase()
  if (l === 'critical' || l === 'high') return 'text-[var(--color-danger)]'
  if (l === 'medium') return 'text-[var(--color-warn, #b45309)]'
  return 'text-[var(--color-ok)]'
}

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
          Demo proposals per stage + your real runs. Each card shows bid, fit, risk, Connects, and
          cover preview. Reset demo restores the full seed board.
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
              className="min-w-[16.5rem] flex-1 border border-[var(--color-line)] bg-[var(--color-surface-muted)]"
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
                      <p className="text-sm font-semibold leading-snug text-[var(--color-ink)]">
                        {card.title}
                      </p>
                      <p className="mt-1 text-xs text-[var(--color-muted)]">{card.client_name}</p>
                      <p className="mt-2 text-xs text-[var(--color-ink-soft)]">
                        {formatUsd(card.amount_usd)} · fit {(card.fit_score * 100).toFixed(0)}%
                        {card.connects_cost != null ? ` · ${card.connects_cost} connects` : ''}
                      </p>
                      <p className="mt-1 flex flex-wrap gap-x-2 gap-y-0.5 text-[11px]">
                        {card.proposal_status ? (
                          <span className="text-[var(--color-muted)]">{card.proposal_status}</span>
                        ) : null}
                        {card.risk_level ? (
                          <span className={riskClass(card.risk_level)}>risk {card.risk_level}</span>
                        ) : null}
                        {card.days_in_stage != null ? (
                          <span className="text-[var(--color-muted)]">
                            {card.days_in_stage}d in stage
                          </span>
                        ) : null}
                      </p>
                      {card.skills && card.skills.length > 0 ? (
                        <p className="mt-1 line-clamp-1 text-[11px] text-[var(--color-muted)]">
                          {card.skills.slice(0, 3).join(' · ')}
                        </p>
                      ) : null}
                      {card.cover_preview ? (
                        <p className="mt-2 line-clamp-2 text-[11px] leading-snug text-[var(--color-ink-soft)]">
                          {card.cover_preview}
                        </p>
                      ) : null}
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
