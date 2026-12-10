import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { ServerApp } from './ServerApp';
import { getProjects, getPublishedPosts } from './content';
import { loadCaseStudies } from './content/loaders';
import {
  BlogListPage,
  BlogPostPage,
  CaseStudyPage,
  LAZY_PAGES,
  PrivacyPage,
  lazyPageFor,
  type LazyPage,
} from './routing/pages';
import { SITE_ORIGIN, type MetaSink, type PageMeta } from './hooks';

export { SITE_ORIGIN };

const PAGE_SOURCES = new Map<LazyPage, string>([
  [BlogListPage, 'src/components/sections/BlogList.tsx'],
  [BlogPostPage, 'src/components/sections/BlogPost.tsx'],
  [CaseStudyPage, 'src/pages/CaseStudy.tsx'],
  [PrivacyPage, 'src/pages/Privacy.tsx'],
]);

/**
 * The source module, from the frontend root, of the split page a path renders,
 * so the prerender can find its chunk in the Vite manifest.
 *
 * @param path - The path to render.
 * @returns The source module path, or undefined when the page is not split out.
 * @throws Error when a split page has no source module mapped.
 */
export function pageSourceFor(path: string): string | undefined {
  const page = lazyPageFor(path);
  if (!page) return undefined;
  const source = PAGE_SOURCES.get(page);
  if (!source) throw new Error(`No source module is mapped for ${path}`);
  return source;
}

/** The path the not found page is prerendered at. */
export const NOT_FOUND_PATH = '/404';

/** One prerendered page: its markup and the metadata its head carries. */
export interface RenderedPage {
  html: string;
  meta: PageMeta;
}

/**
 * Every public path to prerender, the not found page last.
 *
 * @returns The paths, ending with the not found path.
 */
export function prerenderRoutes(): string[] {
  const work = new Set<string>();
  for (const study of loadCaseStudies()) work.add(study.slug);
  for (const project of getProjects()) {
    if (project.slug) work.add(project.slug);
  }
  return [
    '/',
    '/blog',
    '/privacy',
    ...[...work].map((slug) => `/work/${slug}`),
    ...getPublishedPosts().map((post) => `/blog/${post.slug}`),
    NOT_FOUND_PATH,
  ];
}

/** Loads every split page so each one renders synchronously. */
export async function preloadPages(): Promise<void> {
  await Promise.all(LAZY_PAGES.map((page) => page.preload()));
}

/**
 * Renders one path to HTML with the metadata its page set.
 *
 * @param url - The path to render.
 * @returns The page markup and its metadata.
 * @throws Error when the page set no metadata while rendering.
 */
export function render(url: string): RenderedPage {
  const captured: { meta?: PageMeta } = {};
  const sink: MetaSink = (meta) => {
    captured.meta = meta;
  };
  const html = renderToString(createElement(ServerApp, { url, sink }));
  if (!captured.meta) {
    throw new Error(`No page metadata was set while rendering ${url}`);
  }
  return { html, meta: captured.meta };
}
