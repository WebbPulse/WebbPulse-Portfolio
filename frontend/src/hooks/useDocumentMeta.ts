import { createDocumentMeta } from '@webbpulse/app-shell/meta';
import { useLocation } from 'react-router-dom';

export type {
  DocumentMeta,
  MetaSink,
  PageMeta,
} from '@webbpulse/app-shell/meta';

/** The site name every page title ends with. */
export const SITE_NAME = 'Tyler Webb';

/** The public origin canonical links and the sitemap point at. */
export const SITE_ORIGIN = 'https://portfolio.webbpulse.com';

/** The description used when a page does not set its own. */
export const DEFAULT_DESCRIPTION =
  'Tyler Webb, software engineer. Case studies on an issue tracker, a Terraform control plane, a car build tracker and the AWS platform under them.';

/**
 * The full document title for a page title, or the site title alone.
 *
 * @param title - The page title, if the page has one.
 * @returns The document title.
 */
function portfolioTitle(title?: string): string {
  return title ? `${title} | ${SITE_NAME}` : `${SITE_NAME} | Software Engineer`;
}

/**
 * The current router path, read on every render like a hook.
 *
 * @returns The location's pathname.
 */
function useRouterPathname(): string {
  return useLocation().pathname;
}

/**
 * Portfolio's metadata kit: `useDocumentMeta` sets the title, description,
 * canonical link and the Open Graph and Twitter tags for the current page,
 * and hands the same metadata to the prerender through `DocumentMetaSink`.
 */
export const {
  useDocumentMeta,
  DocumentMetaSink,
  canonicalUrl,
  documentTitle,
  resolveMeta,
} = createDocumentMeta({
  name: SITE_NAME,
  origin: SITE_ORIGIN,
  defaultDescription: DEFAULT_DESCRIPTION,
  titleTemplate: portfolioTitle,
  usePathname: useRouterPathname,
});
