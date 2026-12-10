import React, { useState } from 'react';
import { Save, CheckCircle2, AlertCircle } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { api, ApiError } from '../services/api';
import type { NotificationPreferences } from '../types';
import { GlassCard } from '../components/GlassCard';

export const SettingsPage: React.FC = () => {
  const { user, systemStatus, refreshProfile } = useAuth();
  const [prefs, setPrefs] = useState<NotificationPreferences>(
    user?.notification_preferences || {
      in_app_enabled: true,
      email_enabled: false,
      match_alerts: true,
      recovery_alerts: true,
    }
  );
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg(null);
    setError(null);
    try {
      await api.updatePreferences(prefs);
      await refreshProfile();
      setSavedMsg('Notification preferences updated securely.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to update preferences.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h2 className="text-2xl font-display font-bold text-white">Settings</h2>
        <p className="text-sm text-[#A1A1AA]">
          Manage your notification preferences and view account details.
        </p>
      </div>

      <GlassCard className="p-6 space-y-3">
        <h3 className="text-sm font-semibold text-white">Account Identity</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div className="rounded-xl bg-[#0D0B14] border border-white/10 p-3">
            <div className="text-[#A1A1AA]">Display Name</div>
            <div className="text-white font-medium mt-0.5">{user?.display_name}</div>
          </div>
          <div className="rounded-xl bg-[#0D0B14] border border-white/10 p-3">
            <div className="text-[#A1A1AA]">Email</div>
            <div className="text-white font-medium mt-0.5">{user?.email}</div>
          </div>
        </div>
      </GlassCard>

      <GlassCard className="p-6">
        <form onSubmit={handleSave} className="space-y-4">
          <h3 className="text-sm font-semibold text-white">Notification Preferences</h3>

          {(
            [
              {
                key: 'in_app_enabled',
                label: 'In-App Notifications',
                desc: 'Receive real-time alerts inside your Findora AI command center.',
              },
              {
                key: 'match_alerts',
                label: 'AI Match Alerts',
                desc: 'Notify when Agent 2 detects a compatible lost/found candidate.',
              },
              {
                key: 'recovery_alerts',
                label: 'Ownership Verification & Handover Alerts',
                desc: 'Notify on recovery requests, approvals, rejections, and handovers.',
              },
              {
                key: 'email_enabled',
                label: 'Email Notifications',
                desc: systemStatus?.smtp_configured
                  ? 'SMTP is configured; alerts will also be sent via email.'
                  : 'SMTP credentials not configured on server (in-app notifications always active).',
              },
            ] as const
          ).map((item) => (
            <label
              key={item.key}
              className="flex items-start justify-between gap-4 rounded-xl bg-[#0D0B14] border border-white/10 p-4 cursor-pointer"
            >
              <div>
                <div className="text-xs font-semibold text-white">{item.label}</div>
                <div className="text-xs text-[#A1A1AA] mt-0.5">{item.desc}</div>
              </div>
              <input
                type="checkbox"
                checked={prefs[item.key]}
                onChange={(e) => setPrefs((p) => ({ ...p, [item.key]: e.target.checked }))}
                className="mt-1 h-4 w-4 accent-[#A855F7]"
              />
            </label>
          ))}

          {savedMsg && (
            <div className="flex items-center gap-2 text-xs text-[#22C55E]">
              <CheckCircle2 className="w-4 h-4" />
              <span>{savedMsg}</span>
            </div>
          )}

          {error && (
            <div className="flex items-center gap-2 text-xs text-[#EF4444]">
              <AlertCircle className="w-4 h-4" />
              <span>{error}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] text-xs font-semibold text-white shadow-neon"
          >
            <Save className="w-4 h-4" />
            <span>{saving ? 'Saving...' : 'Save Preferences'}</span>
          </button>
        </form>
      </GlassCard>
    </div>
  );
};
