import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { LandingPage } from '../pages/LandingPage';

vi.mock('../hooks/useAuth', () => ({
  useAuth: () => ({
    user: null,
    systemStatus: null,
    loading: false,
    authMode: 'local_dev',
  }),
}));

describe('LandingPage', () => {
  it('renders hero headline, tagline, action buttons, and demo disclaimer', () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    );

    expect(screen.getByText(/WHAT'S LOST CAN BE/i)).toBeInTheDocument();
    expect(
      screen.getAllByText(/Lost Something\? Let Intelligence Find It\./i).length
    ).toBeGreaterThanOrEqual(1);
    expect(screen.getByRole('link', { name: /Report Lost Item/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Report Found Item/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Explore AI Matches/i })).toBeInTheDocument();
    expect(screen.getByText(/Illustrative Demo Testimonials/i)).toBeInTheDocument();
  });
});
