import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { ReportItemPage } from '../pages/ReportItemPage';

vi.mock('../services/api', () => ({
  ApiError: class extends Error {},
  api: {
    createLostItem: vi.fn(),
    createFoundItem: vi.fn(),
  },
}));

describe('ReportItemPage validation', () => {
  it('blocks advancing step 1 with empty required fields and protects found private fields', async () => {
    render(
      <MemoryRouter>
        <ReportItemPage mode="found" />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: /Continue/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      /Item name must be at least 2 characters/i
    );

    fireEvent.change(screen.getByLabelText(/Item Name/i), {
      target: { value: 'Silver Watch' },
    });
    fireEvent.change(screen.getByLabelText(/Primary Color/i), {
      target: { value: 'Silver' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Continue/i }));

    expect(
      await screen.findByText(/Confidential Verification Vault/i)
    ).toBeInTheDocument();

    // Step 2 requires distinguishing_features for found items
    fireEvent.change(screen.getByLabelText(/General Location/i), {
      target: { value: 'Library Atrium' },
    });
    fireEvent.change(screen.getByLabelText(/Public Summary Description/i), {
      target: { value: 'Found an analog wristwatch near study tables.' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Continue/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      /confidential distinguishing features/i
    );
  });
});
