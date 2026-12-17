import { describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Privacy } from './Privacy';
import { getSiteContent } from '../content';

/**
 * Renders the privacy page inside a router, as the app does.
 *
 * @returns The render result.
 */
function renderPage() {
  return render(
    <MemoryRouter>
      <Privacy />
    </MemoryRouter>
  );
}

describe('Privacy', () => {
  it('renders the policy heading inside the page landmark', () => {
    renderPage();

    const main = screen.getByTestId('page-privacy');
    expect(
      within(main).getByRole('heading', { name: /privacy policy/i, level: 1 })
    ).toBeInTheDocument();
    expect(within(main).getByText('Policy')).toBeInTheDocument();
  });

  it('shows the effective date as a machine-readable time', () => {
    renderPage();

    const date = screen.getByText('October 14, 2026');
    expect(date.tagName).toBe('TIME');
    expect(date).toHaveAttribute('datetime', '2026-10-14');
    expect(date.parentElement).toHaveTextContent('Effective October 14, 2026');
  });

  it('renders every clause as a numbered, anchored section', () => {
    renderPage();

    const headings = screen.getAllByRole('heading', { level: 2 });
    expect(headings.map((heading) => heading.textContent)).toEqual([
      'About this site',
      'What is collected',
      'How it is used',
      'What is not done',
      'Service providers',
      'How long it is kept',
      'Your choices',
      'Children',
      'Changes',
      'Contact',
    ]);

    const contact = screen.getByRole('region', { name: 'Contact' });
    expect(contact).toHaveAttribute('id', 'contact');
    expect(within(contact).getByText('10')).toBeInTheDocument();
    expect(
      screen.getByRole('region', { name: 'About this site' })
    ).toHaveAttribute('id', 'about-this-site');
  });

  it('uses the contact address from the committed site content', () => {
    const email = getSiteContent().email ?? 'tyler@webbpulse.com';
    renderPage();

    const links = screen.getAllByRole('link', { name: email });
    expect(links).toHaveLength(2);
    for (const link of links) {
      expect(link).toHaveAttribute('href', `mailto:${email}`);
    }
  });

  it('describes the privacy policy in its own meta description', () => {
    renderPage();

    expect(
      document.head.querySelector('meta[name="description"]')
    ).toHaveAttribute(
      'content',
      expect.stringContaining(
        'How portfolio.webbpulse.com handles visitor data'
      )
    );
  });
});
