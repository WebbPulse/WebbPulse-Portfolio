import { describe, expect, it, vi, beforeEach, afterEach } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Link, Route, Routes } from 'react-router-dom';
import type React from 'react';
import { RouteErrorBoundary } from '@webbpulse/app-shell/react-router';
import { renderErrorFallback, reportRenderError } from './routeErrors';

const SECRET = 'internal detail that must not leak';

/** A child that always throws an ordinary error. */
function Boom(): React.ReactNode {
  throw new Error(SECRET);
}

/** A child that throws what a browser reports for a pruned chunk. */
function StaleChunk(): React.ReactNode {
  throw new TypeError(
    'Failed to fetch dynamically imported module: /assets/BlogList-old.js'
  );
}

/**
 * The shared route error boundary configured the way the app mounts it.
 *
 * @param props - The children to guard.
 * @returns The configured boundary.
 */
function ErrorBoundary({
  children,
}: {
  children: React.ReactNode;
}): React.ReactNode {
  return (
    <RouteErrorBoundary
      fallback={renderErrorFallback}
      onError={reportRenderError}
    >
      {children}
    </RouteErrorBoundary>
  );
}

/**
 * Renders the boundary inside a router at `/`.
 *
 * @param children - What the boundary guards.
 * @returns The render result.
 */
function renderBoundary(children: React.ReactNode) {
  return render(
    <MemoryRouter>
      <ErrorBoundary>{children}</ErrorBoundary>
    </MemoryRouter>
  );
}

describe('ErrorFallback in the route error boundary', () => {
  beforeEach(() => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    window.sessionStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders its children when nothing throws', () => {
    renderBoundary(<p>all good</p>);

    expect(screen.getByText('all good')).toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('renders the fallback when a child throws', () => {
    renderBoundary(<Boom />);

    expect(screen.getByRole('alert')).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: /something went wrong/i, level: 1 })
    ).toBeInTheDocument();
  });

  it('never renders the error message', () => {
    renderBoundary(<Boom />);

    expect(screen.queryByText(SECRET, { exact: false })).toBeNull();
  });

  it('offers a reload button and a link back to home', () => {
    renderBoundary(<Boom />);

    expect(
      screen.getByRole('button', { name: /reload the page/i })
    ).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /back to home/i })).toHaveAttribute(
      'href',
      '/'
    );
  });

  it('reports the error', () => {
    renderBoundary(<Boom />);

    expect(console.error).toHaveBeenCalledWith(
      'Unhandled render error',
      expect.objectContaining({ message: SECRET }),
      expect.anything()
    );
  });

  it('recovers when the visitor navigates away from the broken page', () => {
    render(
      <MemoryRouter initialEntries={['/broken']}>
        <ErrorBoundary>
          <Routes>
            <Route path="/broken" element={<Boom />} />
            <Route path="/" element={<p>home page</p>} />
          </Routes>
        </ErrorBoundary>
        <Link to="/">outside link</Link>
      </MemoryRouter>
    );
    expect(screen.getByRole('alert')).toBeInTheDocument();

    fireEvent.click(screen.getByText('outside link'));

    expect(screen.getByText('home page')).toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('shows a reloading notice instead of an error for a stale chunk', () => {
    renderBoundary(<StaleChunk />);

    expect(screen.getByRole('status')).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: /loading the latest version/i })
    ).toBeInTheDocument();
    expect(screen.queryByRole('button')).toBeNull();
  });
});
