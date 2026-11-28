import { useId, useState } from 'react'
import type { EvidenceItem } from '../types'

export function EvidenceHover({
  claim,
  evidence,
}: {
  claim: string
  evidence: EvidenceItem[]
}) {
  const [open, setOpen] = useState(false)
  const panelId = useId()

  return (
    <span className="relative inline">
      <button
        type="button"
        className="border-b border-dotted border-[var(--color-teal)] text-left text-[var(--color-teal-deep)] hover:bg-[var(--color-teal-soft)]"
        aria-describedby={open ? panelId : undefined}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
      >
        {claim}
      </button>
      {open ? (
        <span
          id={panelId}
          role="tooltip"
          className="absolute left-0 top-full z-20 mt-2 w-72 border border-[var(--color-line)] bg-[var(--color-surface)] p-3 text-left shadow-[0_12px_40px_rgba(20,33,43,0.12)] animate-rise"
        >
          <span className="block text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--color-muted)]">
            Evidence
          </span>
          {evidence.length === 0 ? (
            <span className="mt-2 block text-xs text-[var(--color-danger)]">No linked evidence</span>
          ) : (
            <ul className="mt-2 space-y-2">
              {evidence.map((e) => (
                <li key={e.evidence_id} className="text-xs text-[var(--color-ink-soft)]">
                  <span className="font-semibold text-[var(--color-ink)]">{e.title}</span>
                  <span className="mt-0.5 block">{e.summary}</span>
                  <span className="mt-1 block font-mono text-[10px] text-[var(--color-muted)]">
                    {e.evidence_id}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </span>
      ) : null}
    </span>
  )
}
