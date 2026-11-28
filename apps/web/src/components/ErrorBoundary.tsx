import { Component, type ErrorInfo, type ReactNode } from 'react'

type Props = { children: ReactNode; label?: string }
type State = { error: Error | null }

/** Prevent one page crash from blanking the whole SPA (URL changes, React dead). */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error(this.props.label || 'UI crash', error, info.componentStack)
  }

  render() {
    if (this.state.error) {
      return (
        <div className="space-y-3 py-10" role="alert">
          <h2 className="font-display text-xl text-[var(--color-ink)]">Something went wrong</h2>
          <p className="text-sm text-[var(--color-muted)]">
            {this.state.error.message || 'Unexpected UI error'}
          </p>
          <button
            type="button"
            className="bg-[var(--color-teal)] px-3 py-2 text-sm font-semibold text-[var(--color-on-accent)]"
            onClick={() => this.setState({ error: null })}
          >
            Try again
          </button>
        </div>
      )
    }
    return this.props.children
  }
}
