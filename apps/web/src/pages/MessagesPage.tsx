import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { formatDate } from '../lib/format'
import type { MessageThread } from '../types'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'

export function MessagesPage() {
  const [threads, setThreads] = useState<MessageThread[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [reply, setReply] = useState('')
  const [slots, setSlots] = useState<string[]>([])
  const [status, setStatus] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const data = await api.listThreads()
        if (cancelled) return
        setThreads(data)
        setActiveId(data[0]?.thread_id ?? null)
        const first = data[0]
        if (first?.suggested_reply) {
          setReply(first.suggested_reply.body)
          setSlots(first.suggested_reply.interview_slots)
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load messages')
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  const active = threads.find((t) => t.thread_id === activeId) ?? null

  function selectThread(thread: MessageThread) {
    setActiveId(thread.thread_id)
    setStatus(null)
    if (thread.suggested_reply) {
      setReply(thread.suggested_reply.body)
      setSlots(thread.suggested_reply.interview_slots)
    } else {
      setReply('')
      setSlots([])
    }
  }

  async function approve() {
    if (!active) return
    setBusy(true)
    setStatus(null)
    const outgoing = reply.trim()
    try {
      const res = await api.approveMessage(active.thread_id, {
        reply: outgoing,
        interview_slots: slots,
      })
      setStatus(res.message)
      const sent = {
        id: `local-${Date.now()}`,
        role: 'freelancer' as const,
        body: outgoing,
        created_at: new Date().toISOString(),
      }
      setThreads((prev) =>
        prev.map((t) => {
          if (t.thread_id !== active.thread_id) return t
          const nextMessages = [...t.messages, sent]
          return {
            ...t,
            messages: nextMessages,
            pending_approval: false,
            unread: 0,
            // Keep composer available for follow-ups (don't hide reply box)
            suggested_reply: t.suggested_reply
              ? { ...t.suggested_reply, body: '' }
              : { id: `sug-${t.thread_id}`, body: '', interview_slots: [] },
            last_preview: outgoing.slice(0, 120),
            updated_at: sent.created_at,
          }
        }),
      )
      setReply('')
      setSlots([])
    } catch (err) {
      setStatus(err instanceof Error ? err.message : 'Approve failed')
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <LoadingState label="Loading threads…" />
  if (error) return <ErrorState detail={error} />

  return (
    <div className="animate-rise">
      <header>
        <h1 className="font-display text-3xl text-[var(--color-ink)]">Messages</h1>
        <p className="mt-1 text-sm text-[var(--color-muted)]">
          Suggested replies stay drafts until you approve
        </p>
      </header>

      {threads.length === 0 ? (
        <EmptyState title="No client threads yet" />
      ) : (
        <div className="mt-6 grid gap-4 lg:grid-cols-[16rem_minmax(0,1fr)]">
          <ul className="border border-[var(--color-line)] bg-[var(--color-surface-muted)] divide-y divide-[var(--color-line)]">
            {threads.map((t) => (
              <li key={t.thread_id}>
                <button
                  type="button"
                  onClick={() => selectThread(t)}
                  className={`w-full px-3 py-3 text-left text-sm transition ${
                    activeId === t.thread_id ? 'bg-[var(--color-teal-soft)]' : 'hover:bg-[var(--color-surface)]'
                  }`}
                >
                  <span className="block font-semibold text-[var(--color-ink)]">{t.client_name}</span>
                  <span className="mt-0.5 line-clamp-1 text-xs text-[var(--color-muted)]">
                    {t.last_preview}
                  </span>
                  {t.pending_approval ? (
                    <span className="mt-1 inline-block text-[10px] font-semibold uppercase tracking-wide text-[var(--color-warn)]">
                      Needs approval
                    </span>
                  ) : null}
                </button>
              </li>
            ))}
          </ul>

          {active ? (
            <div className="border border-[var(--color-line)] bg-[var(--color-surface)] p-4">
              <h2 className="font-display text-xl">{active.job_title}</h2>
              <p className="text-sm text-[var(--color-muted)]">{active.client_name}</p>

              <ul className="mt-4 max-h-64 space-y-3 overflow-y-auto border-y border-[var(--color-line)] py-4">
                {active.messages.map((m) => (
                  <li
                    key={m.id}
                    className={`text-sm ${m.role === 'client' ? 'text-[var(--color-ink)]' : 'text-[var(--color-ink-soft)]'}`}
                  >
                    <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
                      {m.role} · {formatDate(m.created_at)}
                    </span>
                    <p className="mt-1">{m.body}</p>
                  </li>
                ))}
              </ul>

              <div className="mt-4 space-y-3">
                <label className="block text-sm">
                  <span className="font-medium">
                    {active.pending_approval ? 'Suggested reply' : 'Write another reply'}
                  </span>
                  <textarea
                    value={reply}
                    onChange={(e) => setReply(e.target.value)}
                    rows={4}
                    placeholder="Type a follow-up…"
                    className="mt-1 w-full border border-[var(--color-line)] bg-[var(--color-paper)] px-3 py-2"
                  />
                </label>
                {slots.length > 0 ? (
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
                      Interview slots
                    </p>
                    <ul className="mt-1 space-y-1 text-sm text-[var(--color-ink-soft)]">
                      {slots.map((s) => (
                        <li key={s}>{formatDate(s)}</li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                <button
                  type="button"
                  disabled={busy || !reply.trim()}
                  onClick={() => void approve()}
                  className="bg-[var(--color-teal)] px-4 py-2 text-sm font-semibold text-[var(--color-on-accent)] hover:bg-[var(--color-teal-deep)] disabled:opacity-50"
                >
                  {busy ? 'Sending…' : 'Approve & send draft'}
                </button>
                {status ? (
                  <p className="text-sm text-[var(--color-ok)]" role="status">
                    {status}
                  </p>
                ) : null}
              </div>
            </div>
          ) : null}
        </div>
      )}
    </div>
  )
}
