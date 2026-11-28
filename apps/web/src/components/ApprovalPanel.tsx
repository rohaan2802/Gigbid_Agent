import { useState } from 'react'
import type { ApprovalAction } from '../types'

export function ApprovalPanel({
  disabled,
  onAction,
  showReason = true,
}: {
  disabled?: boolean
  showReason?: boolean
  onAction: (action: ApprovalAction, reason?: string) => Promise<void> | void
}) {
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState<ApprovalAction | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function run(action: ApprovalAction) {
    if (action === 'reject' && showReason && !reason.trim()) {
      setError('A rejection reason is required.')
      return
    }
    setError(null)
    setBusy(action)
    try {
      await onAction(action, reason.trim() || undefined)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Approval failed')
    } finally {
      setBusy(null)
    }
  }

  return (
    <section
      data-testid="approval-panel"
      aria-label="Approval actions"
      className="border border-[var(--color-line)] bg-[var(--color-surface)]/80 p-4 backdrop-blur-sm"
    >
      <h3 className="font-display text-lg text-[var(--color-ink)]">Human approval</h3>
      <p className="mt-1 text-sm text-[var(--color-muted)]">
        External send and Connects spend wait here until you approve, edit, or reject.
      </p>

      {showReason ? (
        <label className="mt-4 block text-sm">
          <span className="font-medium text-[var(--color-ink-soft)]">Reject reason</span>
          <textarea
            data-testid="reject-reason"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            rows={2}
            className="mt-1 w-full border border-[var(--color-line)] bg-[var(--color-paper)] px-3 py-2 text-sm outline-none focus:border-[var(--color-teal)]"
            placeholder="Required when rejecting"
          />
        </label>
      ) : null}

      {error ? (
        <p className="mt-2 text-sm text-[var(--color-danger)]" role="alert">
          {error}
        </p>
      ) : null}

      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          data-testid="approve-btn"
          disabled={disabled || busy !== null}
          onClick={() => void run('approve')}
          className="bg-[var(--color-teal)] px-4 py-2 text-sm font-semibold text-[var(--color-on-accent)] transition hover:bg-[var(--color-teal-deep)] disabled:opacity-50"
        >
          {busy === 'approve' ? 'Approving…' : 'Approve'}
        </button>
        <button
          type="button"
          data-testid="edit-btn"
          disabled={disabled || busy !== null}
          onClick={() => void run('edit')}
          className="border border-[var(--color-line)] bg-[var(--color-surface)] px-4 py-2 text-sm font-semibold text-[var(--color-ink)] hover:border-[var(--color-teal)] disabled:opacity-50"
        >
          {busy === 'edit' ? 'Saving…' : 'Save edit'}
        </button>
        <button
          type="button"
          data-testid="reject-btn"
          disabled={disabled || busy !== null}
          onClick={() => void run('reject')}
          className="border border-[color-mix(in_oklab,var(--color-danger)_40%,var(--color-line))] px-4 py-2 text-sm font-semibold text-[var(--color-danger)] transition hover:bg-[color-mix(in_oklab,var(--color-danger)_14%,var(--color-surface))] disabled:opacity-50"
        >
          {busy === 'reject' ? 'Rejecting…' : 'Reject'}
        </button>
      </div>
    </section>
  )
}
