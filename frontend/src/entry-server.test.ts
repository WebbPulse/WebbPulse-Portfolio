import { beforeAll, describe, expect, it } from 'vitest';
import {
  NOT_FOUND_PATH,
  preloadPages,
  prerenderRoutes,
  render,
  SITE_ORIGIN,
} from './entry-server';

describe('entry-server render', () => {
  beforeAll(async () => {
    await preloadPages();
  });

  it('renders every prerendered route with its page metadata', () => {
    for (const path of prerenderRoutes()) {
      const page = render(path);

      expect(page.html).not.toBe('');
      expect(page.meta.noindex).toBe(path === NOT_FOUND_PATH);
      expect(page.meta.canonicalUrl).toBe(
        path === NOT_FOUND_PATH ? null : `${SITE_ORIGIN}${path}`
      );
    }
  });
});
