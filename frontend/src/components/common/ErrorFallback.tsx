import type React from 'react';
import type { RouteErrorFallbackProps } from '@webbpulse/app-shell/react-router';
import { Link } from 'react-router-dom';

/** Reloads the page, which picks up the latest build. */
function reloadPage(): void {
  window.location.reload();
}

/**
 * The drawn card shown in place of a page that threw. It never shows the
 * error's message. While a reload for a stale chunk is on its way it says so
 * instead of offering buttons.
 *
 * @param props - The fallback props from the route error boundary.
 * @returns The fallback card.
 */
export function ErrorFallback({
  reloading,
}: Pick<RouteErrorFallbackProps, 'reloading'>): React.ReactNode {
  return (
    <div className="drawing-grid flex min-h-screen items-center justify-center px-4 text-ink">
      <div
        role={reloading ? 'status' : 'alert'}
        className="relative w-full max-w-lg border border-line bg-paper-raised px-6 py-10 sm:px-10"
      >
        <p className="mono-label">
          {reloading ? 'New version' : 'Unexpected error'}
        </p>
        <h1 className="mt-4 text-3xl font-semibold tracking-[-0.02em] text-ink sm:text-4xl">
          {reloading ? 'Loading the latest version' : 'Something went wrong'}
        </h1>
        <p className="mt-4 leading-relaxed text-ink-muted">
          {reloading
            ? 'The site was updated while this tab was open. Reloading now.'
            : 'This page hit an unexpected error. Reloading usually clears it.'}
        </p>
        {!reloading && (
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <button
              type="button"
              onClick={reloadPage}
              className="inline-flex items-center justify-center border border-ink bg-ink px-5 py-3 text-sm font-medium text-paper transition-colors hover:border-accent hover:bg-accent"
            >
              Reload the page
            </button>
            <Link
              to="/"
              className="inline-flex items-center justify-center border border-line-strong px-5 py-3 text-sm font-medium text-ink transition-colors hover:border-ink"
            >
              Back to home
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
