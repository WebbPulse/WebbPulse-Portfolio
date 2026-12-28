import { buildPosts } from './loaders';

const blogFiles = import.meta.glob<string>('./blog/*.md', {
  query: '?raw',
  import: 'default',
  eager: true,
});

const stagingBlogFiles: Record<string, string> =
  import.meta.env.VITE_STAGING_FIXTURES === 'true'
    ? import.meta.glob<string>('./staging/blog/*.md', {
        query: '?raw',
        import: 'default',
        eager: true,
      })
    : {};

const posts = buildPosts({ ...blogFiles, ...stagingBlogFiles }, []);

/**
 * The markdown body of a post, for the post page chunk. Staging builds,
 * which set `VITE_STAGING_FIXTURES=true`, also carry the fixture posts under
 * `content/staging/blog`.
 *
 * @param slug - The post's slug.
 * @returns The body, or undefined when no file has that slug.
 */
export function findPostContent(slug: string): string | undefined {
  return posts.find((post) => post.slug === slug)?.content;
}
