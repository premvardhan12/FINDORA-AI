import React from 'react';
import { Lock, ShieldCheck, KeyRound, EyeOff, FileCheck2 } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { GlassCard } from '../components/GlassCard';

export const SecurityCenterPage: React.FC = () => {
  const { user, systemStatus } = useAuth();

  const controls = [
    {
      icon: KeyRound,
      title: 'Server-Side Token Verification',
      status: systemStatus?.auth_backend === 'firebase' ? 'Firebase ID Token (RS256)' : 'Signed HS256 Dev JWT',
      detail: 'Every protected API endpoint verifies bearer tokens server-side with strict IDOR checks.',
    },
    {
      icon: EyeOff,
      title: 'Found-Item Confidentiality Vault',
      status: 'Enforced',
      detail: 'Distinguishing features, exact storage lockers, and unapproved found item photos never appear in public feeds.',
    },
    {
      icon: FileCheck2,
      title: 'Image Validation & EXIF Stripping',
      status: 'Enforced (JPEG / PNG / WEBP)',
      detail: 'Uploads undergo magic-byte & Pillow verification, size caps (5 MB), dimension resizing, and pixel-only re-encoding.',
    },
    {
      icon: ShieldCheck,
      title: 'Human-Gated Ownership Approval',
      status: 'Mandatory',
      detail: 'AI confidence scores are capped by deterministic metadata guardrails and never auto-confirm ownership.',
    },
  ];

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h2 className="text-2xl font-display font-bold text-white">Security Center</h2>
        <p className="text-sm text-[#A1A1AA]">
          Active cryptographic, privacy, and agent-isolation posture for your Findora AI session.
        </p>
      </div>

      <GlassCard className="p-6 flex flex-wrap items-center justify-between gap-4 border-[#A855F7]/35">
        <div className="flex items-center gap-3.5">
          <div className="w-12 h-12 rounded-xl bg-[#A855F7]/15 border border-[#C084FC]/40 flex items-center justify-center">
            <Lock className="w-6 h-6 text-[#C084FC]" />
          </div>
          <div>
            <div className="text-sm font-semibold text-white">Active Authenticated Session</div>
            <div className="text-xs text-[#A1A1AA] font-mono">
              UID: {user?.uid} • Provider: {user?.auth_provider} • Storage:{' '}
              {systemStatus?.storage_backend || 'detecting...'}
            </div>
          </div>
        </div>
        <span className="text-xs font-semibold px-3 py-1 rounded-full bg-[#22C55E]/15 text-[#22C55E] border border-[#22C55E]/30">
          Zero Secrets in Frontend
        </span>
      </GlassCard>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {controls.map((c) => {
          const Icon = c.icon;
          return (
            <GlassCard key={c.title} className="p-6 space-y-2.5">
              <div className="flex items-center justify-between">
                <Icon className="w-5 h-5 text-[#C084FC]" />
                <span className="text-[11px] font-mono px-2.5 py-0.5 rounded-full bg-purple-500/15 text-purple-200 border border-purple-500/25">
                  {c.status}
                </span>
              </div>
              <h3 className="font-display font-semibold text-base text-white">{c.title}</h3>
              <p className="text-xs text-[#A1A1AA] leading-relaxed">{c.detail}</p>
            </GlassCard>
          );
        })}
      </div>
    </div>
  );
};
