import type React from 'react';
import type { ErrorInfo } from 'react';
import type { RouteErrorFallbackProps } from '@webbpulse/app-shell/react-router';
import { ErrorFallback } from './ErrorFallback';

/**
 * Logs a caught render error with its component stack.
 *
 * @param error - The value that was thrown.
 * @param info - React's component stack for the throw.
 */
export function reportRenderError(error: unknown, info: ErrorInfo): void {
  console.error('Unhandled render error', error, info.componentStack);
}

/**
 * Draws the site's fallback for the shared route error boundary.
 *
 * @param props - What the boundary hands its fallback.
 * @returns The drawn fallback card.
 */
export function renderErrorFallback(
  props: RouteErrorFallbackProps
): React.ReactNode {
  return <ErrorFallback reloading={props.reloading} />;
}
