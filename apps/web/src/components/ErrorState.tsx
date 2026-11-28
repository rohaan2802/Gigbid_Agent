export function ErrorState({
  title = 'Something went wrong',
  detail,
  onRetry,
}: {
  title?: string
  detail?: string
  onRetry?: () => void
}) {
  return (
    <div className="py-10 animate-fade" role="alert">
      <p className="font-display text-xl text-[var(--color-danger)]">{title}</p>
      {detail ? <p className="mt-2 text-sm text-[var(--color-ink-soft)]">{detail}</p> : null}
      {onRetry ? (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 text-sm font-semibold text-[var(--color-teal-deep)] underline-offset-2 hover:underline"
        >
          Try again
        </button>
      ) : null}
    </div>
  )
}
