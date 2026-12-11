import { describe, expect, it } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import Footer from './Footer';

describe('Footer', () => {
  it('links the privacy page inside a labelled legal nav', () => {
    render(
      <MemoryRouter>
        <Footer />
      </MemoryRouter>
    );

    const legal = screen.getByRole('navigation', { name: 'Legal' });
    expect(
      within(legal).getByRole('link', { name: 'Privacy' })
    ).toHaveAttribute('href', '/privacy');
    expect(screen.getByRole('contentinfo')).toContainElement(legal);
  });

  it('navigates to the privacy page client side', () => {
    render(
      <MemoryRouter initialEntries={['/']}>
        <Routes>
          <Route path="/" element={<Footer />} />
          <Route path="/privacy" element={<p>privacy page</p>} />
        </Routes>
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('link', { name: 'Privacy' }));

    expect(screen.getByText('privacy page')).toBeInTheDocument();
  });

  it('keeps the title block above the legal links', () => {
    render(
      <MemoryRouter>
        <Footer />
      </MemoryRouter>
    );

    const footer = screen.getByRole('contentinfo');
    expect(
      within(footer).getByText(/^© \d{4} Tyler Webb$/)
    ).toBeInTheDocument();
    expect(
      within(footer).getByRole('link', { name: 'Tyler Webb' })
    ).toHaveAttribute('href', '/');
  });
});
