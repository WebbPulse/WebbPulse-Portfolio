import { afterEach, describe, expect, it, vi } from 'vitest';

const FIXTURE_SLUG = 'staging-test-post';

/**
 * Loads the post list and post bodies fresh, with `VITE_STAGING_FIXTURES`
 * set to `flag` or left unset.
 *
 * @param flag - The value to give `VITE_STAGING_FIXTURES`, or undefined to leave it unset.
 * @returns The loaded post list and the post body finder.
 */
async function loadWith(flag: string | undefined) {
  vi.resetModules();
  if (flag !== undefined) vi.stubEnv('VITE_STAGING_FIXTURES', flag);
  const { loadPosts } = await import('./loaders');
  const { findPostContent } = await import('./blogBodies');
  return { posts: loadPosts([]), findPostContent };
}

describe('staging fixture posts', () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it('adds one published staging test post when the flag is true', async () => {
    const { posts, findPostContent } = await loadWith('true');
    const fixture = posts.find((post) => post.slug === FIXTURE_SLUG);
    expect(fixture?.title).toBe('Staging test post');
    expect(fixture?.published_at).toBe('2026-12-27');
    expect(findPostContent(FIXTURE_SLUG)).toContain(
      'This is a staging test post.'
    );
  });

  it('leaves the fixture out when the flag is unset', async () => {
    const { posts, findPostContent } = await loadWith(undefined);
    expect(posts.some((post) => post.slug === FIXTURE_SLUG)).toBe(false);
    expect(findPostContent(FIXTURE_SLUG)).toBeUndefined();
  });

  it('leaves the fixture out for any value but true', async () => {
    const { posts } = await loadWith('false');
    expect(posts.some((post) => post.slug === FIXTURE_SLUG)).toBe(false);
  });
});
