import { lazyWithRecovery, type RecoverableLazy } from '@webbpulse/app-shell';

/**
 * A page split into its own chunk that can be loaded ahead of use. Once
 * `preload` has resolved it renders synchronously, so a prerendered route
 * hydrates without suspending; a chunk a deploy has pruned reloads the tab.
 */
export type LazyPage = RecoverableLazy<object>;

/** The blog index, split out of the home page bundle. */
export const BlogListPage: LazyPage = lazyWithRecovery(() =>
  import('../components/sections/BlogList').then((m) => ({
    default: m.BlogList,
  }))
);

/** A single blog post, split out with the markdown renderer. */
export const BlogPostPage: LazyPage = lazyWithRecovery(() =>
  import('../components/sections/BlogPost').then((m) => ({
    default: m.BlogPost,
  }))
);

/** A case study, split out with the markdown renderer. */
export const CaseStudyPage: LazyPage = lazyWithRecovery(() =>
  import('../pages/CaseStudy').then((m) => ({ default: m.CaseStudy }))
);

/** The privacy policy. */
export const PrivacyPage: LazyPage = lazyWithRecovery(() =>
  import('../pages/Privacy').then((m) => ({ default: m.Privacy }))
);

/** Every split page, for the prerender to load before rendering. */
export const LAZY_PAGES: LazyPage[] = [
  BlogListPage,
  BlogPostPage,
  CaseStudyPage,
  PrivacyPage,
];

/**
 * The split page a pathname renders, if it renders one.
 *
 * @param pathname - The path.
 * @returns The lazy page, or undefined when the path renders the home or not found page.
 */
export function lazyPageFor(pathname: string): LazyPage | undefined {
  const path = pathname.length > 1 ? pathname.replace(/\/+$/, '') : pathname;
  if (path === '/blog') return BlogListPage;
  if (/^\/blog\/[^/]+$/.test(path)) return BlogPostPage;
  if (/^\/work\/[^/]+$/.test(path)) return CaseStudyPage;
  if (path === '/privacy') return PrivacyPage;
  return undefined;
}

/**
 * Loads the chunk for the page a pathname renders, if it is split out.
 *
 * @param pathname - The path.
 */
export async function preloadPageFor(pathname: string): Promise<void> {
  await lazyPageFor(pathname)?.preload();
}
