import { describe, expect, it } from 'vitest';
import { renderToString } from 'react-dom/server';
import type { PageMeta } from './hooks';
import { ServerApp } from './ServerApp';

/**
 * Renders the server app at one path and collects the metadata it reports.
 *
 * @param url - The path to render.
 * @returns The rendered markup and every metadata value sent to the sink.
 */
function renderPath(url: string): { html: string; metas: PageMeta[] } {
  const metas: PageMeta[] = [];
  const html = renderToString(
    <ServerApp url={url} sink={(meta) => metas.push(meta)} />
  );
  return { html, metas };
}

describe('ServerApp', () => {
  it('reports the page metadata to the sink instead of the document', () => {
    const { html, metas } = renderPath('/');

    expect(html).not.toBe('');
    expect(metas.length).toBeGreaterThan(0);
    expect(metas.at(-1)?.noindex).toBe(false);
  });

  it('renders the not found page as noindex for an unknown path', () => {
    const { metas } = renderPath('/no-such-page');

    expect(metas.at(-1)?.noindex).toBe(true);
  });
});
