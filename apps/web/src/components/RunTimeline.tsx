import type { RunEvent } from '../types'
import { formatDate } from '../lib/format'

const statusTone: Record<RunEvent['status'], string> = {
  started: 'border-[var(--color-teal)]',
  completed: 'border-[var(--color-ok)]',
  error: 'border-[var(--color-danger)]',
  interrupted: 'border-[var(--color-warn)]',
}

export function RunTimeline({
  events,
  live,
}: {
  events: RunEvent[] | null | undefined
  live?: boolean
}) {
  const list = Array.isArray(events) ? events : []
  if (list.length === 0) {
    return (
      <p className="text-sm text-[var(--color-muted)]">
        {live ? 'Waiting for stream…' : 'No events yet.'}
      </p>
    )
  }

  return (
    <ol className="relative space-y-0 border-l border-[var(--color-line)] pl-5" aria-live="polite">
      {list.map((ev, idx) => (
        <li key={ev.id || `evt-${idx}`} className="relative pb-5 last:pb-0 animate-rise" style={{ animationDelay: `${idx * 40}ms` }}>
          <span
            className={`absolute -left-[1.4rem] top-1.5 h-2.5 w-2.5 rounded-full border-2 bg-[var(--color-surface)] ${statusTone[ev.status] || statusTone.completed} ${
              live && idx === list.length - 1 ? 'animate-pulse-soft' : ''
            }`}
            aria-hidden
          />
          <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
            <span className="font-semibold text-[var(--color-ink)]">{ev.node}</span>
            <span className="text-xs uppercase tracking-wide text-[var(--color-muted)]">{ev.status}</span>
            <time className="text-xs text-[var(--color-muted)]" dateTime={ev.ts}>
              {formatDate(ev.ts)}
            </time>
          </div>
          <p className="mt-0.5 text-sm text-[var(--color-ink-soft)]">{ev.message}</p>
          {ev.detail ? <p className="mt-1 font-mono text-[11px] text-[var(--color-muted)]">{ev.detail}</p> : null}
        </li>
      ))}
    </ol>
  )
}
