import { describe, expect, it } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Experience } from './Experience';

describe('Experience', () => {
  it('shows each certification with its issue year only', () => {
    render(
      <MemoryRouter>
        <Experience />
      </MemoryRouter>
    );

    const table = screen.getByRole('table');
    const rows = within(table).getAllByRole('row').slice(1);
    expect(rows.length).toBeGreaterThan(0);
    rows.forEach((row) => {
      const cells = within(row).getAllByRole('cell');
      expect(cells.at(-1)?.textContent).toMatch(/^\d{4}$/);
    });
    const aws = within(table)
      .getByText('AWS Certified Cloud Practitioner')
      .closest('tr');
    expect(aws).not.toBeNull();
    expect(within(aws!).getByText('2023')).toBeInTheDocument();
  });
});
