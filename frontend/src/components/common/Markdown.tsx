import type React from 'react';
import { useMemo } from 'react';
import { marked, type MarkedToken, type Token } from 'marked';
import { headingId, safeUrl, tokensText } from '../../utils/markdown';

const MARKED_TOKEN_TYPES: ReadonlySet<string> = new Set<MarkedToken['type']>([
  'blockquote',
  'br',
  'checkbox',
  'code',
  'codespan',
  'def',
  'del',
  'em',
  'escape',
  'heading',
  'hr',
  'html',
  'image',
  'link',
  'list',
  'list_item',
  'paragraph',
  'space',
  'strong',
  'table',
  'text',
]);

/**
 * Whether a token is one of marked's built in token types.
 *
 * @param token - The token to check.
 * @returns True when the token is a built in token.
 */
const isMarkedToken = (token: Token): token is MarkedToken =>
  MARKED_TOKEN_TYPES.has(token.type);

/**
 * Render a run of tokens as React nodes.
 *
 * @param tokens - The tokens to render.
 * @returns One node per token, keyed by position.
 */
const renderTokens = (tokens: readonly Token[]): React.ReactNode[] =>
  tokens.map((token, index) => renderToken(token, index));

/**
 * Render one token as a React node. Raw HTML in the markdown is dropped and
 * every text run is escaped by React, so nothing in the source becomes markup.
 *
 * @param token - The token to render.
 * @param key - The React key for the node.
 * @returns The rendered node.
 */
const renderToken = (token: Token, key: number): React.ReactNode => {
  if (!isMarkedToken(token)) return null;
  switch (token.type) {
    case 'space':
    case 'def':
    case 'html':
    case 'checkbox':
      return null;
    case 'heading': {
      const children = renderTokens(token.tokens);
      const id =
        token.depth === 2 || token.depth === 3
          ? headingId(tokensText(token.tokens))
          : undefined;
      switch (token.depth) {
        case 1:
          return <h1 key={key}>{children}</h1>;
        case 2:
          return (
            <h2 key={key} id={id}>
              {children}
            </h2>
          );
        case 3:
          return (
            <h3 key={key} id={id}>
              {children}
            </h3>
          );
        case 4:
          return <h4 key={key}>{children}</h4>;
        case 5:
          return <h5 key={key}>{children}</h5>;
        default:
          return <h6 key={key}>{children}</h6>;
      }
    }
    case 'paragraph':
      return <p key={key}>{renderTokens(token.tokens)}</p>;
    case 'text':
      return token.tokens ? renderTokens(token.tokens) : token.text;
    case 'escape':
      return token.text;
    case 'strong':
      return <strong key={key}>{renderTokens(token.tokens)}</strong>;
    case 'em':
      return <em key={key}>{renderTokens(token.tokens)}</em>;
    case 'del':
      return <del key={key}>{renderTokens(token.tokens)}</del>;
    case 'codespan':
      return <code key={key}>{token.text}</code>;
    case 'code':
      return (
        <pre key={key}>
          <code>{token.text}</code>
        </pre>
      );
    case 'br':
      return <br key={key} />;
    case 'hr':
      return <hr key={key} />;
    case 'blockquote':
      return <blockquote key={key}>{renderTokens(token.tokens)}</blockquote>;
    case 'link': {
      const href = safeUrl(token.href);
      const children = renderTokens(token.tokens);
      return href === undefined ? (
        <span key={key}>{children}</span>
      ) : (
        <a key={key} href={href} title={token.title ?? undefined}>
          {children}
        </a>
      );
    }
    case 'image': {
      const src = safeUrl(token.href);
      return src === undefined ? null : (
        <img
          key={key}
          src={src}
          alt={token.text}
          title={token.title ?? undefined}
        />
      );
    }
    case 'list': {
      const items = token.items.map((item, index) => (
        <li key={index}>{renderTokens(item.tokens)}</li>
      ));
      return token.ordered ? (
        <ol key={key} start={token.start === '' ? undefined : token.start}>
          {items}
        </ol>
      ) : (
        <ul key={key}>{items}</ul>
      );
    }
    case 'list_item':
      return <li key={key}>{renderTokens(token.tokens)}</li>;
    case 'table':
      return (
        <table key={key}>
          <thead>
            <tr>
              {token.header.map((cell, index) => (
                <th key={index}>{renderTokens(cell.tokens)}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {token.rows.map((row, rowIndex) => (
              <tr key={rowIndex}>
                {row.map((cell, index) => (
                  <td key={index}>{renderTokens(cell.tokens)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      );
  }
};

/**
 * Markdown rendered as React elements rather than an HTML string, so it needs
 * no `dangerouslySetInnerHTML` and renders the same on the server and the
 * client. Raw HTML in the source is dropped, link and image URLs are limited
 * to safe schemes, and h2 and h3 get the anchor ids {@link extractHeadings}
 * links to.
 *
 * @param props - The markdown source and the wrapper's class name.
 * @returns The rendered markdown in a div.
 */
export function Markdown({
  source,
  className,
}: {
  source: string;
  className?: string;
}): React.ReactNode {
  const nodes = useMemo(
    () => renderTokens(marked.lexer(source, { gfm: true, breaks: true })),
    [source]
  );
  return <div className={className}>{nodes}</div>;
}
