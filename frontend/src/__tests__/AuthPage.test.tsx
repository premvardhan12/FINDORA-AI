import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthPage } from '../pages/AuthPage';

const mockLogin = vi.fn();
const mockRegister = vi.fn();
const mockReset = vi.fn();

vi.mock('../hooks/useAuth', () => ({
  useAuth: () => ({
    user: null,
    authMode: 'local_dev',
    login: mockLogin,
    register: mockRegister,
    sendPasswordReset: mockReset,
  }),
}));

describe('AuthPage', () => {
  it('validates invalid email and short password before submitting', async () => {
    render(
      <MemoryRouter>
        <AuthPage />
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText(/Email Address/i), {
      target: { value: 'not-an-email' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Sign In to Dashboard/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      /valid email address/i
    );
    expect(mockLogin).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText(/Email Address/i), {
      target: { value: 'alex@findora.test' },
    });
    fireEvent.change(screen.getByLabelText(/Password/i), {
      target: { value: 'short' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Sign In to Dashboard/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/at least 8 characters/i);
  });

  it('switches to register mode and submits valid credentials', async () => {
    mockRegister.mockResolvedValueOnce(undefined);
    render(
      <MemoryRouter>
        <AuthPage />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: /Create Account/i }));
    fireEvent.change(screen.getByLabelText(/Full Name/i), {
      target: { value: 'Alex Rivera' },
    });
    fireEvent.change(screen.getByLabelText(/Email Address/i), {
      target: { value: 'alex@findora.test' },
    });
    fireEvent.change(screen.getByLabelText(/Password/i), {
      target: { value: 'StrongPass!2026' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Create Verified Account/i }));

    await waitFor(() =>
      expect(mockRegister).toHaveBeenCalledWith(
        'alex@findora.test',
        'StrongPass!2026',
        'Alex Rivera'
      )
    );
  });
});
