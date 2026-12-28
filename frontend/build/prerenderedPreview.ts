import type { Plugin } from 'vite';

/** The part of a preview server request the rewrite reads and changes. */
interface RewritableRequest {
  url?: string;
}

/**
 * The URL a request is served from, rewritten the way the `spa-frontend`
 * CloudFront viewer-request function rewrites it: an extensionless path gets
 * `/index.html` appended, so a prerendered route is served its own page.
 *
 * @param url - The request URL, path and optional query.
 * @returns The rewritten URL, or undefined when the request is left alone.
 */
export function prerenderedUrl(url: string): string | undefined {
  const queryStart = url.search(/[?#]/);
  const pathname = queryStart === -1 ? url : url.slice(0, queryStart);
  const suffix = queryStart === -1 ? '' : url.slice(queryStart);
  if (
    pathname === '' ||
    pathname.endsWith('/') ||
    pathname.startsWith('/.well-known/')
  ) {
    return undefined;
  }
  const lastSegment = pathname.slice(pathname.lastIndexOf('/') + 1);
  if (lastSegment.includes('.')) return undefined;
  return `${pathname}/index.html${suffix}`;
}

/**
 * Serves each prerendered route's own `index.html` from `vite preview`.
 *
 * Vite's preview answers `/blog` with the root `index.html`, so the page is
 * rendered from scratch after its chunk loads instead of painting from the
 * prerendered markup as it does behind CloudFront. A path with no prerendered
 * page still reaches Vite's SPA fallback, since the rewritten `.html` file
 * does not exist.
 *
 * @returns The Vite plugin.
 */
export function prerenderedPreview(): Plugin {
  return {
    name: 'webbpulse:prerendered-preview',
    configurePreviewServer(server) {
      server.middlewares.use(
        (req: RewritableRequest, _res: unknown, next: () => void) => {
          const rewritten =
            req.url === undefined ? undefined : prerenderedUrl(req.url);
          if (rewritten !== undefined) req.url = rewritten;
          next();
        }
      );
    },
  };
}
