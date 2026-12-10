import React, { useCallback, useEffect, useState } from 'react';
import {
  ShieldCheck,
  CheckCircle2,
  XCircle,
  Clock,
  Lock,
  AlertCircle,
  PackageCheck,
} from 'lucide-react';
import { api, ApiError } from '../services/api';
import type { RecoveryRequest } from '../types';
import { GlassCard } from '../components/GlassCard';
import { SkeletonCard } from '../components/SkeletonCard';

export const RecoveryRequestsPage: React.FC = () => {
  const [requests, setRequests] = useState<RecoveryRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [reviewing, setReviewing] = useState<RecoveryRequest | null>(null);
  const [decision, setDecision] = useState<'approve' | 'reject'>('approve');
  const [reviewerNote, setReviewerNote] = useState('');
  const [handoverInstructions, setHandoverInstructions] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const loadRequests = useCallback(async () => {
    setLoading(true);
    try {
      const list = await api.getRecoveryRequests();
      setRequests(list);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load recovery requests.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadRequests();
  }, [loadRequests]);

  const handleDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reviewing) return;
    if (reviewerNote.trim().length < 3) {
      setError('Please enter a brief review note (minimum 3 characters).');
      return;
    }
    if (decision === 'approve' && handoverInstructions.trim().length < 5) {
      setError('Please provide safe pickup/handover instructions for the verified owner.');
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await api.decideRecoveryRequest(reviewing.id, {
        decision,
        reviewer_note: reviewerNote.trim(),
        handover_instructions:
          decision === 'approve' ? handoverInstructions.trim() : undefined,
      });
      setReviewing(null);
      setReviewerNote('');
      setHandoverInstructions('');
      await loadRequests();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Decision submission failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleComplete = async (reqId: string) => {
    setError(null);
    try {
      await api.completeRecovery(reqId);
      await loadRequests();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to mark handover complete.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-display font-bold text-white">Recovery Requests</h2>
        <p className="text-sm text-[#A1A1AA]">
          Private ownership verification queue. Finders review answers and hold exclusive approval
          authority before handover.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-xl bg-[#EF4444]/10 border border-[#EF4444]/30 px-4 py-3 text-xs text-[#EF4444] flex items-center gap-2"
        >
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="space-y-4">
          <SkeletonCard className="h-44" />
          <SkeletonCard className="h-44" />
        </div>
      ) : requests.length === 0 ? (
        <GlassCard className="p-10 text-center space-y-2">
          <ShieldCheck className="w-8 h-8 text-[#C084FC] mx-auto" />
          <h3 className="text-lg font-display font-semibold text-white">
            No Recovery Requests Yet
          </h3>
          <p className="text-sm text-[#A1A1AA]">
            When an owner requests verification from the AI Match Center, it appears here for
            private review.
          </p>
        </GlassCard>
      ) : (
        <div className="space-y-4">
          {requests.map((req) => {
            const statusColor =
              req.status === 'completed' || req.status === 'approved'
                ? 'bg-[#22C55E]/15 text-[#22C55E] border-[#22C55E]/30'
                : req.status === 'rejected'
                ? 'bg-[#EF4444]/15 text-[#EF4444] border-[#EF4444]/30'
                : 'bg-[#F59E0B]/15 text-[#F59E0B] border-[#F59E0B]/30';

            return (
              <GlassCard key={req.id} className="p-6 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span
                        className={`text-xs font-semibold px-2.5 py-0.5 rounded-full border capitalize ${statusColor}`}
                      >
                        {req.status.replace('_', ' ')}
                      </span>
                      <span className="text-[11px] font-mono uppercase px-2.5 py-0.5 rounded-full bg-purple-500/15 text-purple-200 border border-purple-500/25">
                        Your Role: {req.viewer_role}
                      </span>
                    </div>
                    <h3 className="text-lg font-display font-semibold text-white mt-2">
                      {req.item_title}
                    </h3>
                  </div>

                  <div className="text-xs text-[#A1A1AA] flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5 text-[#C084FC]" />
                    <span>{new Date(req.updated_at).toLocaleString()}</span>
                  </div>
                </div>

                {/* Finder-only private AI alignment score */}
                {req.viewer_role === 'finder' && req.verification_match_score != null && (
                  <div className="rounded-xl bg-purple-950/25 border border-purple-500/30 p-4 space-y-1.5">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-[#C084FC] flex items-center gap-1.5">
                        <Lock className="w-3.5 h-3.5" />
                        <span>Agent 3 Private Verification Assessment (Finder Only)</span>
                      </span>
                      <span className="font-mono font-bold text-white">
                        {req.verification_match_score}% alignment
                      </span>
                    </div>
                    <p className="text-xs text-[#A1A1AA]">{req.ai_verification_assessment}</p>
                  </div>
                )}

                {/* Submitted Q&A */}
                <div className="space-y-2">
                  <div className="text-xs font-semibold text-[#A1A1AA] uppercase tracking-wide">
                    Submitted Verification Answers
                  </div>
                  {req.answers.map((qa, idx) => (
                    <div
                      key={idx}
                      className="rounded-xl bg-[#0D0B14] border border-white/10 px-4 py-3 text-xs space-y-1"
                    >
                      <div className="text-purple-200 font-medium">{qa.question}</div>
                      <div className="text-white">{qa.answer}</div>
                    </div>
                  ))}
                  {req.claimant_note && (
                    <div className="text-xs text-[#A1A1AA]">
                      <strong className="text-white">Claimant Note:</strong> {req.claimant_note}
                    </div>
                  )}
                </div>

                {req.reviewer_note && (
                  <div className="rounded-xl bg-white/[0.03] border border-white/10 p-3.5 text-xs space-y-1">
                    <div className="font-semibold text-white">Finder Review Note</div>
                    <div className="text-[#A1A1AA]">{req.reviewer_note}</div>
                  </div>
                )}

                {req.handover_instructions && (
                  <div className="rounded-xl bg-[#22C55E]/10 border border-[#22C55E]/30 p-4 text-xs space-y-1">
                    <div className="font-semibold text-[#22C55E] flex items-center gap-1.5">
                      <PackageCheck className="w-4 h-4" />
                      <span>Approved Handover Instructions</span>
                    </div>
                    <p className="text-white">{req.handover_instructions}</p>
                  </div>
                )}

                {/* Actions */}
                <div className="flex flex-wrap justify-end gap-3 pt-1">
                  {req.viewer_role === 'finder' && req.status === 'pending_review' && (
                    <>
                      <button
                        type="button"
                        onClick={() => {
                          setReviewing(req);
                          setDecision('reject');
                        }}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#EF4444]/15 hover:bg-[#EF4444]/25 border border-[#EF4444]/40 text-xs font-semibold text-rose-200"
                      >
                        <XCircle className="w-4 h-4" />
                        <span>Reject Claim</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setReviewing(req);
                          setDecision('approve');
                        }}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#22C55E]/20 hover:bg-[#22C55E]/30 border border-[#22C55E]/40 text-xs font-semibold text-emerald-200"
                      >
                        <CheckCircle2 className="w-4 h-4" />
                        <span>Approve Ownership</span>
                      </button>
                    </>
                  )}

                  {req.status === 'approved' && (
                    <button
                      type="button"
                      onClick={() => void handleComplete(req.id)}
                      className="inline-flex items-center gap-1.5 px-5 py-2 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] text-xs font-semibold text-white shadow-neon"
                    >
                      <CheckCircle2 className="w-4 h-4" />
                      <span>Confirm Physical Handover Complete</span>
                    </button>
                  )}
                </div>
              </GlassCard>
            );
          })}
        </div>
      )}

      {/* Finder Decision Modal */}
      {reviewing && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Review Ownership Claim"
          className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <GlassCard className="w-full max-w-md p-6 space-y-4 border-[#C084FC]/40">
            <h3 className="font-display font-bold text-lg text-white">
              {decision === 'approve' ? 'Approve Ownership & Set Handover' : 'Reject Ownership Claim'}
            </h3>
            <form onSubmit={handleDecision} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                  Review Note *
                </label>
                <textarea
                  rows={2}
                  required
                  value={reviewerNote}
                  onChange={(e) => setReviewerNote(e.target.value)}
                  placeholder={
                    decision === 'approve'
                      ? 'Details matched private distinguishing marks.'
                      : 'Submitted answers did not match confidential details.'
                  }
                  className="w-full px-3.5 py-2 rounded-xl bg-[#0D0B14] border border-purple-500/30 text-sm text-white"
                />
              </div>

              {decision === 'approve' && (
                <div>
                  <label className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                    Safe Handover Instructions *
                  </label>
                  <textarea
                    rows={3}
                    required
                    value={handoverInstructions}
                    onChange={(e) => setHandoverInstructions(e.target.value)}
                    placeholder="Meet at Main Security Desk or Library Info Counter during staffed hours."
                    className="w-full px-3.5 py-2 rounded-xl bg-[#0D0B14] border border-purple-500/30 text-sm text-white"
                  />
                </div>
              )}

              <div className="flex justify-end gap-2.5">
                <button
                  type="button"
                  onClick={() => setReviewing(null)}
                  className="px-4 py-2 rounded-xl bg-white/5 text-xs font-semibold text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className={`px-5 py-2 rounded-xl text-xs font-semibold text-white ${
                    decision === 'approve'
                      ? 'bg-[#22C55E] hover:bg-emerald-500'
                      : 'bg-[#EF4444] hover:bg-red-500'
                  }`}
                >
                  {submitting
                    ? 'Saving...'
                    : decision === 'approve'
                    ? 'Confirm Approval'
                    : 'Confirm Rejection'}
                </button>
              </div>
            </form>
          </GlassCard>
        </div>
      )}
    </div>
  );
};
