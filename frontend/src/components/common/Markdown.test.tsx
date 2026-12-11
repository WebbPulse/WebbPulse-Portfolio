import { describe, expect, it } from 'vitest';
import { render } from '@testing-library/react';
import { renderToString } from 'react-dom/server';
import { extractHeadings, safeUrl } from '../../utils/markdown';
import { Markdown } from './Markdown';

describe('Markdown', () => {
  it('renders block and inline markdown as elements', () => {
    const { container } = render(
      <Markdown
        source={
          '## Getting Started\n\nSome **bold**, *em* and `code`.\n\n- one\n- two\n\n1. first\n\n> quoted\n\n---\n\n```\nblock\n```\n\n| a | b |\n| - | - |\n| 1 | 2 |'
        }
        className="prose"
      />
    );

    const root = container.firstElementChild;
    expect(root).toHaveClass('prose');
    expect(root?.querySelector('h2#getting-started')).toHaveTextContent(
      'Getting Started'
    );
    expect(root?.querySelector('p strong')).toHaveTextContent('bold');
    expect(root?.querySelector('p em')).toHaveTextContent('em');
    expect(root?.querySelector('p code')).toHaveTextContent('code');
    expect(root?.querySelectorAll('ul li')).toHaveLength(2);
    expect(root?.querySelector('ol li')).toHaveTextContent('first');
    expect(root?.querySelector('blockquote')).toHaveTextContent('quoted');
    expect(root?.querySelector('hr')).not.toBeNull();
    expect(root?.querySelector('pre code')).toHaveTextContent('block');
    expect(root?.querySelector('tbody td')).toHaveTextContent('1');
  });

  it('gives h2 and h3 the ids the table of contents links to', () => {
    const source = '## Tags &lt;b&gt; & more\n\n### Use `x` here';
    const { container } = render(<Markdown source={source} />);

    const ids = Array.from(container.querySelectorAll('h2, h3')).map(
      (heading) => heading.id
    );
    expect(ids).toEqual(extractHeadings(source).map((heading) => heading.id));
  });

  it('never turns raw HTML in the source into markup', () => {
    const { container } = render(
      <Markdown
        source={
          '<script>alert(1)</script>\n\n<img src=x onerror=alert(1)>\n\nHi <b onclick="x()">there</b>'
        }
      />
    );

    expect(container.querySelector('script')).toBeNull();
    expect(container.querySelector('img')).toBeNull();
    expect(container.querySelector('b')).toBeNull();
    expect(container.querySelector('[onclick]')).toBeNull();
    expect(container).toHaveTextContent('Hi there');
  });

  it('drops links and images with unsafe schemes', () => {
    const { container } = render(
      <Markdown
        source={
          '[bad](javascript:alert(1)) [good](https://example.com) [local](/work/x)\n\n![x](javascript:alert(1))'
        }
      />
    );

    const hrefs = Array.from(container.querySelectorAll('a')).map((link) =>
      link.getAttribute('href')
    );
    expect(hrefs).toEqual(['https://example.com', '/work/x']);
    expect(container).toHaveTextContent('bad');
    expect(container.querySelector('img')).toBeNull();
  });

  it('renders the same markup on the server', () => {
    const html = renderToString(<Markdown source={'## Hello\n\ntext'} />);
    expect(html).toBe('<div><h2 id="hello">Hello</h2><p>text</p></div>');
  });
});

describe('safeUrl', () => {
  it.each([
    'https://example.com',
    'http://example.com',
    'mailto:a@example.com',
    '#section',
    '/work/x',
    'relative/path',
    './x',
    '../x',
  ])('keeps %s', (href) => {
    expect(safeUrl(href)).toBe(href);
  });

  it.each([
    'javascript:alert(1)',
    ' JavaScript:alert(1)',
    'data:text/html,<script>alert(1)</script>',
    'vbscript:x',
  ])('drops %s', (href) => {
    expect(safeUrl(href)).toBeUndefined();
  });
});
