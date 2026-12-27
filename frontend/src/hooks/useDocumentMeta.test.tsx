import { afterEach, describe, expect, it } from 'vitest';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import {
  DEFAULT_DESCRIPTION,
  DocumentMetaSink,
  canonicalUrl,
  documentTitle,
  useDocumentMeta,
  type DocumentMeta,
  type PageMeta,
} from './useDocumentMeta';

/**
 * A page that sets the given metadata.
 *
 * @param props - The metadata to set.
 * @returns Nothing visible.
 */
function Page(props: DocumentMeta) {
  useDocumentMeta(props);
  return null;
}

/**
 * Renders a page at a path, reporting its metadata to a collector.
 *
 * @param path - The route path.
 * @param meta - The metadata the page sets.
 * @returns The metadata the sink received, last first.
 */
function renderAt(path: string, meta: DocumentMeta): PageMeta[] {
  const received: PageMeta[] = [];
  render(
    <MemoryRouter initialEntries={[path]}>
      <DocumentMetaSink.Provider value={(page) => received.unshift(page)}>
        <Page {...meta} />
      </DocumentMetaSink.Provider>
    </MemoryRouter>
  );
  return received;
}

/**
 * Reads a head tag's attribute.
 *
 * @param selector - The tag selector.
 * @param attribute - The attribute to read.
 * @returns The value, or null when the tag is absent.
 */
function headValue(selector: string, attribute = 'content'): string | null {
  return document.head.querySelector(selector)?.getAttribute(attribute) ?? null;
}

describe('useDocumentMeta', () => {
  afterEach(() => {
    document.head.innerHTML = '';
    document.title = '';
  });

  it('titles pages with the site name and the bare site with its tagline', () => {
    expect(documentTitle('Blog')).toBe('Blog | Tyler Webb');
    expect(documentTitle()).toBe('Tyler Webb | Software Engineer');
  });

  it('builds canonical URLs on the portfolio origin without trailing slashes', () => {
    expect(canonicalUrl('/')).toBe('https://portfolio.webbpulse.com/');
    expect(canonicalUrl('/blog/')).toBe('https://portfolio.webbpulse.com/blog');
  });

  it('hands the prerender the resolved metadata for the current route', () => {
    const [meta] = renderAt('/work/standupless', { title: 'Standupless' });

    expect(meta).toEqual({
      title: 'Standupless | Tyler Webb',
      description: DEFAULT_DESCRIPTION,
      canonicalUrl: 'https://portfolio.webbpulse.com/work/standupless',
      noindex: false,
    });
  });

  it('writes the title, description, canonical and social tags to the head', () => {
    renderAt('/blog', { title: 'Blog', description: 'Posts.' });

    expect(document.title).toBe('Blog | Tyler Webb');
    expect(headValue('meta[name="description"]')).toBe('Posts.');
    expect(headValue('meta[property="og:title"]')).toBe('Blog | Tyler Webb');
    expect(headValue('meta[property="og:url"]')).toBe(
      'https://portfolio.webbpulse.com/blog'
    );
    expect(headValue('meta[name="twitter:description"]')).toBe('Posts.');
    expect(headValue('link[rel="canonical"]', 'href')).toBe(
      'https://portfolio.webbpulse.com/blog'
    );
    expect(headValue('meta[name="robots"]')).toBeNull();
  });

  it('marks a noindex page and drops its canonical link', () => {
    const [meta] = renderAt('/missing', {
      title: 'Page not found',
      noindex: true,
    });

    expect(meta?.canonicalUrl).toBeNull();
    expect(headValue('meta[name="robots"]')).toBe('noindex');
    expect(headValue('link[rel="canonical"]', 'href')).toBeNull();
  });
});
