import { useCallback, useEffect, useMemo, useState } from 'react'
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

const STAGE_SET = new Set<string>(stages)

function riskClass(level?: string) {
  const l = (level || '').toLowerCase()
  if (l === 'critical' || l === 'high') return 'text-[var(--color-danger)]'
  if (l === 'medium') return 'text-[var(--color-warn, #b45309)]'
  return 'text-[var(--color-ok)]'
}

function normalizeStage(raw: string | undefined): PipelineStage {
  const s = String(raw || 'drafted').toLowerCase() as PipelineStage
  return STAGE_SET.has(s) ? s : 'drafted'
}

export function PipelinePage() {
  const [cards, setCards] = useState<PipelineCard[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async (opts?: { soft?: boolean }) => {
    if (!opts?.soft) {
      setLoading(true)
      setError(null)
    }
    try {
      const data = await api.listPipeline()
      setCards(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load pipeline')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  // Mobile back / bfcache: refetch so columns don't keep a broken layout state
  useEffect(() => {
    function onPageShow(e: PageTransitionEvent) {
      if (e.persisted) void load({ soft: true })
    }
    function onVisible() {
      if (document.visibilityState === 'visible') void load({ soft: true })
    }
    window.addEventListener('pageshow', onPageShow)
    document.addEventListener('visibilitychange', onVisible)
    return () => {
      window.removeEventListener('pageshow', onPageShow)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [load])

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
    for (const c of cards) {
      map[normalizeStage(c.stage)].push(c)
    }
    return map
  }, [cards])

  if (loading && cards.length === 0) return <LoadingState label="Loading pipeline…" />
  if (error && cards.length === 0) return <ErrorState detail={error} onRetry={() => void load()} />

  return (
    <div className="animate-rise w-full max-w-full">
      <header>
        <h1 className="font-display text-2xl text-[var(--color-ink)] sm:text-3xl">Pipeline</h1>
        <p className="mt-1 text-sm text-[var(--color-muted)]">
          Demo proposals per stage + your real runs. Swipe sideways on mobile to see every column.
          Reset demo restores the full seed board.
        </p>
      </header>

      {cards.length === 0 ? (
        <EmptyState title="Pipeline is empty" detail="Approved proposals will land in Drafted." />
      ) : (
        <div
          className="pipeline-board mt-6 flex w-full max-w-full gap-3 overflow-x-auto pb-6"
          style={{ WebkitOverflowScrolling: 'touch', touchAction: 'pan-x pan-y' }}
        >
          {stages.map((stage) => (
            <section
              key={stage}
              aria-label={`${stage}, ${byStage[stage].length} cards`}
              className="pipeline-column flex w-[17rem] min-w-[17rem] max-w-[17rem] flex-none shrink-0 flex-col border border-[var(--color-line)] bg-[var(--color-surface-muted)]"
            >
              <h2 className="shrink-0 border-b border-[var(--color-line)] bg-[var(--color-surface-muted)] px-3 py-2 text-xs font-semibold uppercase tracking-[0.14em] text-[var(--color-muted)]">
                <span className="block truncate">
                  {stage}
                  <span className="ml-1 font-bold text-[var(--color-ink)]">
                    · {byStage[stage].length}
                  </span>
                </span>
              </h2>
              <ul className="pipeline-column-list min-h-0 flex-1 space-y-2 overflow-y-auto overscroll-y-contain p-2">
                {byStage[stage].map((card, idx) => (
                  <li key={`${stage}-${card.id || card.job_id || idx}`}>
                    <Link
                      to={`/jobs/${encodeURIComponent(card.job_id)}`}
                      state={{ from: 'pipeline' }}
                      className="block border border-transparent bg-[var(--color-surface)] p-3 transition hover:border-[var(--color-teal)]"
                    >
                      <p className="text-sm font-semibold leading-snug text-[var(--color-ink)] break-words">
                        {card.title || card.job_id || 'Untitled'}
                      </p>
                      <p className="mt-1 text-xs text-[var(--color-muted)] break-words">
                        {card.client_name || 'Client'}
                      </p>
                      <p className="mt-2 text-xs text-[var(--color-ink-soft)]">
                        {formatUsd(card.amount_usd)} · fit{' '}
                        {Number.isFinite(card.fit_score)
                          ? `${(card.fit_score <= 1 ? card.fit_score * 100 : card.fit_score).toFixed(0)}%`
                          : '—'}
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
