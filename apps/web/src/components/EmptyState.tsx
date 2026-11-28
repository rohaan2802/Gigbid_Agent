export function EmptyState({
  title,
  detail,
}: {
  title: string
  detail?: string
}) {
  return (
    <div className="py-12 text-center animate-fade" role="status">
      <p className="font-display text-xl text-[var(--color-ink)]">{title}</p>
      {detail ? <p className="mt-2 text-sm text-[var(--color-muted)] max-w-md mx-auto">{detail}</p> : null}
    </div>
  )
}
