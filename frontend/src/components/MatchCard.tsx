import React, { useState } from 'react';
import {
  Sparkles,
  Check,
  AlertTriangle,
  ShieldQuestion,
  ChevronDown,
  ChevronUp,
  ArrowRight,
} from 'lucide-react';
import type { MatchSummary } from '../types';
import { GlassCard } from './GlassCard';
import { ProtectedImage } from './ProtectedImage';
import { AgentPipelineViz } from './AgentPipelineViz';

interface MatchCardProps {
  match: MatchSummary;
  onRequestVerification?: (match: MatchSummary) => void;
  onNavigateRecovery?: () => void;
}

export const MatchCard: React.FC<MatchCardProps> = ({
  match,
  onRequestVerification,
  onNavigateRecovery,
}) => {
  const [showTrace, setShowTrace] = useState(false);

  const badgeStyles =
    match.confidence_score >= 80
      ? 'bg-[#22C55E]/15 text-[#22C55E] border-[#22C55E]/35'
      : match.confidence_score >= 55
      ? 'bg-[#A855F7]/20 text-[#C084FC] border-[#A855F7]/40'
      : 'bg-[#F59E0B]/15 text-[#F59E0B] border-[#F59E0B]/35';

  return (
    <GlassCard className="p-6 space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`text-xs font-semibold px-2.5 py-1 rounded-full border ${badgeStyles}`}
            >
              {match.confidence_score}% Confidence •{' '}
              {match.match_status.replace('_', ' ').toUpperCase()}
            </span>
            <span className="text-[11px] font-mono px-2.5 py-1 rounded-full bg-white/5 border border-white/10 text-[#A1A1AA]">
              {match.ai_mode === 'gemini_hybrid'
                ? 'Gemini Multimodal + Deterministic'
                : 'Deterministic Metadata Mode'}
            </span>
            <span className="text-[11px] uppercase font-mono px-2.5 py-1 rounded-full bg-purple-500/10 text-purple-200 border border-purple-500/20">
              Role: {match.viewer_role}
            </span>
          </div>
          <h3 className="text-lg font-display font-semibold text-white pt-1">
            {match.lost_item?.title || 'Lost Item'} ↔ {match.found_item?.title || 'Found Item'}
          </h3>
        </div>

        <div className="text-right">
          <div className="text-2xl font-display font-bold text-[#C084FC]">
            {match.confidence_score}%
          </div>
          <div className="text-[11px] text-[#A1A1AA]">
            Deterministic: {match.deterministic_score}%
            {match.ai_raw_score != null ? ` • AI: ${match.ai_raw_score}%` : ''}
          </div>
        </div>
      </div>

      {/* Side-by-side item snapshots (Found private details are strictly redacted) */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {match.lost_item && (
          <div className="rounded-xl bg-[#0D0B14]/80 border border-white/10 p-3.5 space-y-2.5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-rose-300 uppercase tracking-wide">
                Lost Report
              </span>
              <span className="text-[#A1A1AA]">{match.lost_item.general_location}</span>
            </div>
            <ProtectedImage
              imageUrl={match.lost_item.image_url}
              alt={match.lost_item.title}
              className="w-full h-36 object-cover rounded-lg"
            />
            <p className="text-xs text-[#A1A1AA] line-clamp-2">{match.lost_item.description}</p>
          </div>
        )}

        {match.found_item && (
          <div className="rounded-xl bg-[#0D0B14]/80 border border-white/10 p-3.5 space-y-2.5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-emerald-300 uppercase tracking-wide">
                Found Report (Protected)
              </span>
              <span className="text-[#A1A1AA]">{match.found_item.general_location}</span>
            </div>
            <ProtectedImage
              imageUrl={match.found_item.image_url}
              imageRestricted={match.found_item.image_restricted}
              alt={match.found_item.title}
              className="w-full h-36 object-cover rounded-lg"
            />
            <p className="text-xs text-[#A1A1AA] line-clamp-2">{match.found_item.description}</p>
          </div>
        )}
      </div>

      {/* Sub-dimension metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs">
        {[
          { label: 'Visual Similarity', val: match.visual_similarity },
          { label: 'Description', val: match.description_similarity },
          { label: 'Location', val: match.location_proximity },
          { label: 'Time Alignment', val: match.time_proximity },
        ].map((dim) => (
          <div
            key={dim.label}
            className="rounded-xl bg-white/[0.03] border border-white/10 px-3 py-2"
          >
            <div className="text-[11px] text-[#A1A1AA]">{dim.label}</div>
            <div className="font-semibold text-white capitalize mt-0.5">{dim.val}</div>
          </div>
        ))}
      </div>

      {/* Reasoning & Breakdown */}
      <div className="rounded-xl bg-purple-950/20 border border-purple-500/20 p-4 space-y-3">
        <div className="flex items-center gap-2 text-xs font-semibold text-[#C084FC]">
          <Sparkles className="w-4 h-4" />
          <span>AI Match Explanation (Not Proof of Ownership)</span>
        </div>
        <p className="text-sm text-[#F8FAFC] leading-relaxed">{match.reasoning}</p>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1 text-xs">
          <div>
            <div className="font-semibold text-[#22C55E] mb-1">Matching Characteristics</div>
            <ul className="space-y-1 text-[#A1A1AA]">
              {match.matching_characteristics.map((c, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <Check className="w-3.5 h-3.5 text-[#22C55E] shrink-0 mt-0.5" />
                  <span>{c}</span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <div className="font-semibold text-[#F59E0B] mb-1">Differences / Uncertainties</div>
            {match.differences.length > 0 ? (
              <ul className="space-y-1 text-[#A1A1AA]">
                {match.differences.map((d, idx) => (
                  <li key={idx} className="flex items-start gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5 text-[#F59E0B] shrink-0 mt-0.5" />
                    <span>{d}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-[#A1A1AA]">No major metadata discrepancies detected.</p>
            )}
          </div>
        </div>
      </div>

      {/* Actions & Trace Toggle */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
        <button
          type="button"
          onClick={() => setShowTrace((v) => !v)}
          className="inline-flex items-center gap-1.5 text-xs font-medium text-purple-300 hover:text-white transition-colors"
        >
          {showTrace ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          <span>{showTrace ? 'Hide Agent Trace' : `View Agent Trace (${match.agent_trace.length})`}</span>
        </button>

        <div className="flex items-center gap-3">
          {match.viewer_role === 'owner' &&
            match.verification_status === 'unrequested' &&
            match.confidence_score >= 55 &&
            onRequestVerification && (
              <button
                type="button"
                onClick={() => onRequestVerification(match)}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] hover:from-[#C084FC] hover:to-[#A855F7] text-white text-xs font-semibold shadow-neon transition-all"
              >
                <ShieldQuestion className="w-4 h-4" />
                <span>Request Ownership Verification</span>
              </button>
            )}

          {match.verification_status !== 'unrequested' && onNavigateRecovery && (
            <button
              type="button"
              onClick={onNavigateRecovery}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-white/5 hover:bg-purple-500/20 border border-purple-500/30 text-xs font-semibold text-purple-200 transition-colors"
            >
              <span className="capitalize">
                Status: {match.verification_status.replace('_', ' ')}
              </span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>

      {showTrace && <AgentPipelineViz steps={match.agent_trace} />}
    </GlassCard>
  );
};
