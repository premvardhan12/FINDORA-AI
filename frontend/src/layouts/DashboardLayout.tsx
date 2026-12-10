import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  LayoutDashboard,
  SearchX,
  PackageCheck,
  Sparkles,
  FolderKanban,
  Bell,
  ShieldCheck,
  Lock,
  Settings,
  LogOut,
  Menu,
  X,
  Radar,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { useReducedMotionPref } from '../hooks/useReducedMotionPref';
import { api } from '../services/api';
import { MouseGlow } from '../components/MouseGlow';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Overview', icon: LayoutDashboard },
  { to: '/report-lost', label: 'Report Lost Item', icon: SearchX },
  { to: '/report-found', label: 'Report Found Item', icon: PackageCheck },
  { to: '/matches', label: 'AI Match Center', icon: Sparkles },
  { to: '/my-reports', label: 'My Reports', icon: FolderKanban },
  { to: '/notifications', label: 'Notifications', icon: Bell },
  { to: '/recovery', label: 'Recovery Requests', icon: ShieldCheck },
  { to: '/security', label: 'Security Center', icon: Lock },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const DashboardLayout: React.FC = () => {
  const { user, systemStatus, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const reducedMotion = useReducedMotionPref();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    setMobileOpen(false);
    let active = true;
    api
      .getNotifications()
      .then((res) => {
        if (active) setUnreadCount(res.unread_count);
      })
      .catch(() => {
        // ignore transient error
      });
    return () => {
      active = false;
    };
  }, [location.pathname]);

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  const SidebarContent = (
    <div className="flex flex-col h-full">
      <div className="px-5 py-6 border-b border-purple-500/20">
        <NavLink to="/" className="flex items-center gap-3 group">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#A855F7] to-[#8B5CF6] flex items-center justify-center shadow-neon">
            <Radar className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="font-display font-bold text-base tracking-wide text-white group-hover:text-[#C084FC] transition-colors">
              FINDORA AI
            </div>
            <div className="text-[11px] text-[#A1A1AA]">Recovery Intelligence</div>
          </div>
        </NavLink>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto" aria-label="Dashboard Navigation">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isNotifications = item.to === '/notifications';
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `relative flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'text-white bg-gradient-to-r from-[#A855F7]/25 to-[#8B5CF6]/15 border border-[#C084FC]/40 shadow-neon'
                    : 'text-[#A1A1AA] hover:text-white hover:bg-white/5 border border-transparent'
                }`
              }
            >
              <span className="flex items-center gap-3">
                <Icon className="w-4 h-4 text-[#C084FC]" />
                <span>{item.label}</span>
              </span>
              {isNotifications && unreadCount > 0 && (
                <span className="px-2 py-0.5 text-[11px] font-semibold rounded-full bg-[#A855F7] text-white">
                  {unreadCount}
                </span>
              )}
            </NavLink>
          );
        })}
      </nav>

      <div className="p-4 border-t border-purple-500/20 space-y-3">
        <div className="rounded-xl bg-[#0D0B14] border border-purple-500/20 px-3 py-2.5 text-[11px] space-y-1">
          <div className="flex items-center justify-between">
            <span className="text-[#A1A1AA]">Gemini AI</span>
            <span
              className={`font-semibold ${
                systemStatus?.gemini_configured ? 'text-[#22C55E]' : 'text-[#F59E0B]'
              }`}
            >
              {systemStatus?.gemini_configured ? 'Connected' : 'Fallback Mode'}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-[#A1A1AA]">Auth / DB</span>
            <span className="font-mono text-purple-200">
              {systemStatus?.auth_backend === 'firebase' ? 'Firebase/GCP' : 'Local Dev'}
            </span>
          </div>
        </div>

        <button
          type="button"
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3.5 py-2.5 rounded-xl bg-white/5 hover:bg-[#EF4444]/15 border border-white/10 hover:border-[#EF4444]/40 text-xs font-semibold text-[#F8FAFC] transition-colors"
        >
          <LogOut className="w-4 h-4" />
          <span>Sign Out</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#07070B] bg-cyber-grid text-[#F8FAFC] flex relative">
      <MouseGlow />

      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-72 shrink-0 bg-[#0D0B14]/90 backdrop-blur-xl border-r border-purple-500/20 sticky top-0 h-screen z-20">
        {SidebarContent}
      </aside>

      {/* Mobile Drawer */}
      <AnimatePresence>
        {mobileOpen && (
          <div className="fixed inset-0 z-50 lg:hidden flex">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileOpen(false)}
              className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            />
            <motion.aside
              initial={reducedMotion ? undefined : { x: -280 }}
              animate={{ x: 0 }}
              exit={reducedMotion ? undefined : { x: -280 }}
              transition={{ type: 'spring', damping: 28, stiffness: 280 }}
              className="relative w-72 max-w-[85vw] bg-[#0D0B14] border-r border-purple-500/30 h-full z-10"
            >
              <button
                type="button"
                aria-label="Close navigation menu"
                onClick={() => setMobileOpen(false)}
                className="absolute top-5 right-4 p-2 rounded-lg bg-white/5 text-[#A1A1AA] hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
              {SidebarContent}
            </motion.aside>
          </div>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 relative z-10">
        <header className="sticky top-0 z-20 bg-[#07070B]/80 backdrop-blur-xl border-b border-purple-500/20 px-4 sm:px-8 py-4 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label="Open navigation menu"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-xl bg-white/5 border border-white/10 text-white"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div>
              <h1 className="text-sm sm:text-base font-display font-semibold text-white">
                {NAV_ITEMS.find((n) => n.to === location.pathname)?.label || 'Command Center'}
              </h1>
              <p className="text-xs text-[#A1A1AA] hidden sm:block">
                Lost Something? Let Intelligence Find It.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => navigate('/notifications')}
              aria-label={`Notifications (${unreadCount} unread)`}
              className="relative p-2.5 rounded-xl bg-white/5 hover:bg-purple-500/15 border border-white/10 transition-colors"
            >
              <Bell className="w-4 h-4 text-[#C084FC]" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-[#A855F7] text-[10px] font-bold flex items-center justify-center text-white">
                  {unreadCount}
                </span>
              )}
            </button>
            <div className="hidden sm:flex items-center gap-2.5 px-3 py-1.5 rounded-xl bg-white/5 border border-purple-500/20">
              <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-[#A855F7] to-[#8B5CF6] flex items-center justify-center text-xs font-bold">
                {user?.display_name?.charAt(0).toUpperCase() || 'F'}
              </div>
              <div className="text-left leading-tight">
                <div className="text-xs font-semibold text-white">{user?.display_name}</div>
                <div className="text-[10px] text-[#A1A1AA]">{user?.email}</div>
              </div>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-8 max-w-7xl w-full mx-auto">
          <motion.div
            key={location.pathname}
            initial={reducedMotion ? undefined : { opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2 }}
          >
            <Outlet />
          </motion.div>
        </main>
      </div>
    </div>
  );
};
