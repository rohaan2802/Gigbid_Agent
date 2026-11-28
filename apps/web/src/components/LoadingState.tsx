export function LoadingState({ label = 'Loading…' }: { label?: string }) {
  return (
    <div
      className="flex items-center gap-3 py-10 text-[var(--color-muted)] animate-fade"
      role="status"
      aria-live="polite"
    >
      <span
        className="h-4 w-4 rounded-full border-2 border-[var(--color-line)] border-t-[var(--color-teal)] animate-spin"
        aria-hidden
      />
      <span className="text-sm">{label}</span>
    </div>
  )
}
