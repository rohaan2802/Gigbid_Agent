import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../lib/api'
import type { AgentRun, RunEvent } from '../types'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { RunTimeline } from '../components/RunTimeline'

export function RunViewerPage() {
  const { id = '' } = useParams()
  const [run, setRun] = useState<AgentRun | null>(null)
  const [events, setEvents] = useState<RunEvent[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [live, setLive] = useState(true)

  useEffect(() => {
    let cancelled = false
    let stopStream: (() => void) | undefined

    ;(async () => {
      setLoading(true)
      setError(null)
      try {
        const data = await api.getRun(id)
        if (cancelled) return
        const initialEvents = Array.isArray(data.events) ? data.events : []
        setRun({ ...data, events: initialEvents })
        setEvents(initialEvents)
        setLoading(false)

        stopStream = api.streamRun(id, {
          onEvent: (ev) => {
            if (!ev?.id) return
            setEvents((prev) => {
              if (prev.some((p) => p.id === ev.id)) return prev
              return [...prev, ev]
            })
          },
          onDone: () => setLive(false),
          onError: () => setLive(false),
        })
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Failed to load run')
          setLoading(false)
        }
      }
    })()

    return () => {
      cancelled = true
      stopStream?.()
    }
  }, [id])

  if (loading) return <LoadingState label="Connecting to run stream…" />
  if (error) return <ErrorState detail={error} />
  if (!run) return <ErrorState title="Run not found" />

  return (
    <div className="animate-rise space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link to={`/jobs/${run.job_id}`} className="text-sm text-[var(--color-muted)] hover:text-[var(--color-teal-deep)]">
            ← Job
          </Link>
          <h1 className="mt-2 font-display text-3xl text-[var(--color-ink)]">Agent run</h1>
          <p className="mt-1 text-sm text-[var(--color-muted)]">
            {run.run_id} · {run.status}
            {live ? (
              <span className="ml-2 inline-flex items-center gap-1 text-[var(--color-teal)]">
                <span className="h-1.5 w-1.5 rounded-full bg-[var(--color-teal)] animate-pulse-soft" aria-hidden />
                live
              </span>
            ) : null}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {run.pending_approval ? (
            <Link
              to={`/studio/${run.job_id}`}
              className="bg-[var(--color-teal)] px-3 py-2 text-sm font-semibold text-[var(--color-on-accent)]"
            >
              Open approval
            </Link>
          ) : null}
          {run.trace_url ? (
            <a
              href={run.trace_url}
              target="_blank"
              rel="noreferrer"
              className="border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2 text-sm font-semibold"
            >
              Full trace
            </a>
          ) : null}
        </div>
      </div>

      <section className="border border-[var(--color-line)] bg-[var(--color-surface)] p-5">
        <h2 className="font-display text-xl">Timeline</h2>
        <div className="mt-4">
          <RunTimeline events={events} live={live} />
        </div>
      </section>
    </div>
  )
}
