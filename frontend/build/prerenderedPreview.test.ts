import { describe, expect, it } from 'vitest';
import { prerenderedUrl } from './prerenderedPreview.ts';

describe('prerenderedUrl', () => {
  it('serves an extensionless route its own index.html', () => {
    expect(prerenderedUrl('/blog')).toBe('/blog/index.html');
    expect(prerenderedUrl('/work/standupless')).toBe(
      '/work/standupless/index.html'
    );
  });

  it('keeps the query string', () => {
    expect(prerenderedUrl('/blog?ref=nav')).toBe('/blog/index.html?ref=nav');
  });

  it('leaves the root and trailing-slash paths to the static server', () => {
    expect(prerenderedUrl('/')).toBeUndefined();
    expect(prerenderedUrl('/blog/')).toBeUndefined();
  });

  it('leaves files with an extension and well-known paths alone', () => {
    expect(prerenderedUrl('/assets/index-abc.js')).toBeUndefined();
    expect(prerenderedUrl('/.well-known/security')).toBeUndefined();
  });
});
