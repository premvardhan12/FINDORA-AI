import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { MotionConfig } from 'framer-motion';
import { AuthProvider } from './hooks/useAuth';
import { ProtectedRoute } from './components/ProtectedRoute';
import { DashboardSkeleton } from './components/SkeletonCard';
import { DashboardLayout } from './layouts/DashboardLayout';
import { LandingPage } from './pages/LandingPage';
import { AuthPage } from './pages/AuthPage';

const OverviewPage = lazy(() =>
  import('./pages/OverviewPage').then((m) => ({ default: m.OverviewPage }))
);
const ReportItemPage = lazy(() =>
  import('./pages/ReportItemPage').then((m) => ({ default: m.ReportItemPage }))
);
const MatchCenterPage = lazy(() =>
  import('./pages/MatchCenterPage').then((m) => ({ default: m.MatchCenterPage }))
);
const MyReportsPage = lazy(() =>
  import('./pages/MyReportsPage').then((m) => ({ default: m.MyReportsPage }))
);
const NotificationsPage = lazy(() =>
  import('./pages/NotificationsPage').then((m) => ({ default: m.NotificationsPage }))
);
const RecoveryRequestsPage = lazy(() =>
  import('./pages/RecoveryRequestsPage').then((m) => ({ default: m.RecoveryRequestsPage }))
);
const SecurityCenterPage = lazy(() =>
  import('./pages/SecurityCenterPage').then((m) => ({ default: m.SecurityCenterPage }))
);
const SettingsPage = lazy(() =>
  import('./pages/SettingsPage').then((m) => ({ default: m.SettingsPage }))
);

export const AppRoutes: React.FC = () => (
  <Suspense
    fallback={
      <div className="min-h-screen bg-[#07070B] p-8">
        <DashboardSkeleton />
      </div>
    }
  >
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/auth" element={<AuthPage />} />

      <Route
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/dashboard" element={<OverviewPage />} />
        <Route path="/report-lost" element={<ReportItemPage mode="lost" />} />
        <Route path="/report-found" element={<ReportItemPage mode="found" />} />
        <Route path="/matches" element={<MatchCenterPage />} />
        <Route path="/my-reports" element={<MyReportsPage />} />
        <Route path="/notifications" element={<NotificationsPage />} />
        <Route path="/recovery" element={<RecoveryRequestsPage />} />
        <Route path="/security" element={<SecurityCenterPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </Suspense>
);

export const App: React.FC = () => {
  return (
    <MotionConfig reducedMotion="user">
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </MotionConfig>
  );
};

export default App;
