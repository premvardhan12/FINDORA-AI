import React, { useCallback, useEffect, useState } from 'react';
import { Bell, CheckCheck, Sparkles, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';
import type { NotificationItem } from '../types';
import { GlassCard } from '../components/GlassCard';
import { SkeletonCard } from '../components/SkeletonCard';

export const NotificationsPage: React.FC = () => {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getNotifications();
      setItems(res.items);
      setUnreadCount(res.unread_count);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const markOne = async (id: string) => {
    await api.markNotificationRead(id);
    await load();
  };

  const markAll = async () => {
    await api.markAllNotificationsRead();
    await load();
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-display font-bold text-white">Notifications</h2>
          <p className="text-sm text-[#A1A1AA]">
            {unreadCount} unread {unreadCount === 1 ? 'alert' : 'alerts'} from Agent 4 &amp; Recovery Coordinator.
          </p>
        </div>
        {unreadCount > 0 && (
          <button
            type="button"
            onClick={() => void markAll()}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-white/5 hover:bg-purple-500/20 border border-purple-500/30 text-xs font-semibold text-purple-200"
          >
            <CheckCheck className="w-4 h-4" />
            <span>Mark All as Read</span>
          </button>
        )}
      </div>

      {loading ? (
        <div className="space-y-3">
          <SkeletonCard className="h-24" />
          <SkeletonCard className="h-24" />
        </div>
      ) : items.length === 0 ? (
        <GlassCard className="p-10 text-center space-y-2">
          <Bell className="w-8 h-8 text-[#C084FC] mx-auto" />
          <h3 className="text-base font-semibold text-white">Inbox Clear</h3>
          <p className="text-xs text-[#A1A1AA]">
            You will be notified immediately when AI detects a match or a verification update arrives.
          </p>
        </GlassCard>
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <GlassCard
              key={n.id}
              className={`p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 ${
                !n.read ? 'border-[#C084FC]/50 shadow-neon' : 'opacity-80'
              }`}
            >
              <div className="flex items-start gap-3.5">
                <div className="w-10 h-10 rounded-xl bg-purple-500/15 border border-purple-500/30 flex items-center justify-center shrink-0">
                  {n.type === 'potential_match' ? (
                    <Sparkles className="w-5 h-5 text-[#C084FC]" />
                  ) : (
                    <ShieldCheck className="w-5 h-5 text-[#22C55E]" />
                  )}
                </div>
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <h3 className="text-sm font-semibold text-white">{n.title}</h3>
                    {!n.read && (
                      <span className="w-2 h-2 rounded-full bg-[#A855F7]" aria-label="Unread" />
                    )}
                  </div>
                  <p className="text-xs text-[#A1A1AA]">{n.message}</p>
                  <p className="text-[11px] font-mono text-zinc-500">
                    {new Date(n.created_at).toLocaleString()}
                    {n.email_dispatched ? ' • Email Sent' : ''}
                  </p>
                </div>
              </div>

              {!n.read && (
                <button
                  type="button"
                  onClick={() => void markOne(n.id)}
                  className="px-3.5 py-1.5 rounded-lg bg-purple-500/20 hover:bg-purple-500/30 border border-purple-500/30 text-xs font-semibold text-purple-200 shrink-0"
                >
                  Mark Read
                </button>
              )}
            </GlassCard>
          ))}
        </div>
      )}
    </div>
  );
};
