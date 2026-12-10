import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { OverviewPage } from '../pages/OverviewPage';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { api } from '../services/api';

vi.mock('../hooks/useAuth', () => ({
  useAuth: () => ({
    user: {
      uid: 'u1',
      email: 'alex@findora.test',
      display_name: 'Alex',
      role: 'user',
      auth_provider: 'local_dev',
    },
    systemStatus: {
      service: 'FINDORA AI',
      environment: 'test',
      auth_backend: 'local_dev',
      storage_backend: 'local_dev',
      media_backend: 'local_dev',
      gemini_configured: false,
      gemini_model: null,
      smtp_configured: false,
    },
    logout: vi.fn(),
  }),
}));

vi.mock('../services/api', () => ({
  ApiError: class extends Error {},
  api: {
    getDashboardAnalytics: vi.fn(),
    getNotifications: vi.fn(),
  },
}));

describe('Dashboard rendering, error handling, and mobile navigation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.getNotifications).mockResolvedValue({ unread_count: 2, items: [] });
  });

  it('renders real KPI values from backend analytics', async () => {
    vi.mocked(api.getDashboardAnalytics).mockResolvedValueOnce({
      total_lost_reports: 4,
      total_found_reports: 3,
      potential_ai_matches: 2,
      successfully_recovered_items: 1,
      pending_verifications: 1,
      average_match_confidence: 82.5,
      recovery_rate_percent: 25.0,
      category_breakdown: [{ category: 'Electronics', lost: 2, found: 2, recovered: 1 }],
      activity_trend: [{ date: '12-10', lost: 1, found: 1, matches: 1 }],
      confidence_distribution: [{ band: '80-100% (Strong)', count: 2 }],
      recent_reports: [],
      recent_matches: [],
      recent_activity: [],
      system_capabilities: { gemini_configured: false },
    });

    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <Routes>
          <Route element={<DashboardLayout />}>
            <Route path="/dashboard" element={<OverviewPage />} />
          </Route>
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Intelligence Overview/i)).toBeInTheDocument();
    expect(screen.getByText('Total Lost Reports')).toBeInTheDocument();
    expect(screen.getByText('Total Found Reports')).toBeInTheDocument();
    expect(screen.getByText('Potential AI Matches')).toBeInTheDocument();
    expect(screen.getByText('Successfully Recovered Items')).toBeInTheDocument();

    // Test mobile drawer open/close interaction
    const menuBtn = screen.getByRole('button', { name: /Open navigation menu/i });
    fireEvent.click(menuBtn);
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /Close navigation menu/i })).toBeInTheDocument()
    );
  });

  it('displays error banner cleanly when analytics request fails', async () => {
    const { ApiError } = await import('../services/api');
    vi.mocked(api.getDashboardAnalytics).mockRejectedValueOnce(
      new ApiError('Backend offline', 503)
    );

    render(
      <MemoryRouter>
        <OverviewPage />
      </MemoryRouter>
    );

    expect(await screen.findByText(/Unable to load dashboard analytics|Backend offline/i)).toBeInTheDocument();
  });
});
