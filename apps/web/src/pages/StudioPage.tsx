import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../lib/api'
import { formatUsd } from '../lib/format'
import type { ApprovalAction, EvidenceItem, ProposalDraft } from '../types'
import { ApprovalPanel } from '../components/ApprovalPanel'
import { ErrorState } from '../components/ErrorState'
import { EvidenceHover } from '../components/EvidenceHover'
import { LoadingState } from '../components/LoadingState'

export function StudioPage() {
  const { id = '' } = useParams()
  const [draft, setDraft] = useState<ProposalDraft | null>(null)
  const [letter, setLetter] = useState('')
  const [answers, setAnswers] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [statusMsg, setStatusMsg] = useState<string | null>(null)
  const [showDryRun, setShowDryRun] = useState(false)
  const [evidenceMap, setEvidenceMap] = useState<Record<string, EvidenceItem>>({})

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      setLoading(true)
      setError(null)
      try {
        const [proposal, job] = await Promise.all([api.getProposal(id), api.getJob(id)])
        if (cancelled) return
        setDraft(proposal)
        setLetter(proposal.cover_letter)
        setAnswers(proposal.screening_answers)
        const map: Record<string, EvidenceItem> = {}
        for (const row of job.fit.matrix) {
          for (const e of row.evidence) map[e.evidence_id] = e
        }
        setEvidenceMap(map)
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load studio')
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [id])

  const claimNodes = useMemo(() => {
    if (!draft) return null
    return draft.claims.map((c) => (
      <li key={c.claim} className="text-sm">
        <EvidenceHover
          claim={c.claim}
          evidence={c.evidence_ids.map((eid) => evidenceMap[eid]).filter(Boolean)}
        />
        {!c.verified ? (
          <span className="ml-2 text-xs text-[var(--color-danger)]">unverified</span>
        ) : null}
      </li>
    ))
  }, [draft, evidenceMap])

  async function onAction(action: ApprovalAction, reason?: string) {
    if (!draft) return
    if (action === 'edit') {
      const updated = await api.updateProposal(draft.proposal_id, {
        cover_letter: letter,
        screening_answers: answers,
      })
      setDraft(updated)
      setStatusMsg('Draft saved. Graph will resume with your edits on approve.')
    }

    const res = await api.submitApproval({
      thread_id: draft.run_id,
      action,
      edited_draft: letter,
      edited_answers: answers,
      reason,
      dry_run: false,
    })
    setStatusMsg(res.message)
    setDraft((prev) =>
      prev
        ? {
            ...prev,
            status:
              action === 'reject' ? 'rejected' : action === 'edit' ? 'edited' : 'approved',
          }
        : prev,
    )
  }

  async function previewDryRun() {
    if (!draft) return
    const preview = await api.dryRunProposal(draft.proposal_id)
    setDraft(preview)
    setShowDryRun(true)
  }

  if (loading) return <LoadingState label="Opening proposal studio…" />
  if (error) return <ErrorState detail={error} />
  if (!draft) return <ErrorState title="Proposal not found" />

  return (
    <div className="animate-rise space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link to={`/jobs/${id}`} className="text-sm text-[var(--color-muted)] hover:text-[var(--color-teal-deep)]">
            ← Job detail
          </Link>
          <h1 className="mt-2 font-display text-3xl text-[var(--color-ink)]">Proposal studio</h1>
          <p className="mt-1 text-sm text-[var(--color-muted)]">
            Status · {draft.status} · {draft.connects_cost} Connects · run{' '}
            <Link className="text-[var(--color-teal-deep)] underline-offset-2 hover:underline" to={`/runs/${draft.run_id}`}>
              {draft.run_id}
            </Link>
          </p>
        </div>
        <button
          type="button"
          data-testid="dry-run-btn"
          onClick={() => void previewDryRun()}
          className="border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2 text-sm font-semibold hover:border-[var(--color-teal)]"
        >
          Dry-run preview
        </button>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <div className="space-y-4">
          <label className="block">
            <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
              Cover letter
            </span>
            <textarea
              data-testid="draft-editor"
              value={letter}
              onChange={(e) => setLetter(e.target.value)}
              rows={12}
              className="mt-2 w-full border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-3 text-sm leading-relaxed outline-none focus:border-[var(--color-teal)]"
            />
          </label>

          {answers.map((a, i) => (
            <label key={i} className="block">
              <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
                Screening answer {i + 1}
              </span>
              <textarea
                value={a}
                onChange={(e) => {
                  const next = [...answers]
                  next[i] = e.target.value
                  setAnswers(next)
                }}
                rows={4}
                className="mt-2 w-full border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-3 text-sm outline-none focus:border-[var(--color-teal)]"
              />
            </label>
          ))}
        </div>

        <aside className="space-y-4">
          <section className="border border-[var(--color-line)] bg-[var(--color-surface)] p-4">
            <h2 className="font-display text-lg">Claims · hover for evidence</h2>
            <ul className="mt-3 space-y-2">{claimNodes}</ul>
          </section>

          <section className="border border-[var(--color-line)] bg-[var(--color-surface)] p-4">
            <h2 className="font-display text-lg">Critic</h2>
            <ul className="mt-3 space-y-2">
              {draft.critic_comments.map((c) => (
                <li key={c.id} className="text-sm text-[var(--color-ink-soft)]">
                  <span className="font-semibold text-[var(--color-ink)]">{c.severity}</span> · {c.message}
                </li>
              ))}
            </ul>
          </section>

          <section className="border border-[var(--color-line)] bg-[var(--color-surface)] p-4">
            <h2 className="font-display text-lg">Compliance</h2>
            <ul className="mt-3 space-y-2">
              {draft.compliance_comments.map((c) => (
                <li key={c.id} className="text-sm text-[var(--color-ink-soft)]">
                  <span className="font-semibold text-[var(--color-ink)]">{c.rule}</span> · {c.message}
                </li>
              ))}
            </ul>
          </section>

          <ApprovalPanel onAction={onAction} />

          {statusMsg ? (
            <p data-testid="approval-status" className="text-sm text-[var(--color-ok)]" role="status">
              {statusMsg}
            </p>
          ) : null}
        </aside>
      </div>

      {showDryRun && draft.dry_run ? (
        <section
          data-testid="dry-run-preview"
          className="border border-[var(--color-teal)] bg-[var(--color-teal-soft)]/40 p-4 animate-fade"
        >
          <h2 className="font-display text-xl">Dry-run preview</h2>
          <p className="mt-1 text-sm text-[var(--color-ink-soft)]">{draft.dry_run.note}</p>
          <dl className="mt-3 grid gap-3 sm:grid-cols-3 text-sm">
            <div>
              <dt className="text-xs uppercase tracking-wide text-[var(--color-muted)]">Bid</dt>
              <dd className="font-semibold">{formatUsd(draft.dry_run.would_send.bid_amount_usd)}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase tracking-wide text-[var(--color-muted)]">Connects</dt>
              <dd className="font-semibold">{draft.dry_run.connects_cost}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase tracking-wide text-[var(--color-muted)]">Marketplace</dt>
              <dd className="font-semibold">{draft.dry_run.marketplace}</dd>
            </div>
          </dl>
          <pre className="mt-3 max-h-48 overflow-auto whitespace-pre-wrap border border-[var(--color-line)] bg-[var(--color-surface)] p-3 text-xs text-[var(--color-ink-soft)]">
            {draft.dry_run.would_send.cover_letter}
          </pre>
        </section>
      ) : null}
    </div>
  )
}
