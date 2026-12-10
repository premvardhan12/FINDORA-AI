import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, RefreshCw, ShieldQuestion, X, AlertCircle } from 'lucide-react';
import { api, ApiError } from '../services/api';
import type { MatchSummary, VerificationAnswerItem } from '../types';
import { GlassCard } from '../components/GlassCard';
import { MatchCard } from '../components/MatchCard';
import { SkeletonCard } from '../components/SkeletonCard';

export const MatchCenterPage: React.FC = () => {
  const navigate = useNavigate();
  const [matches, setMatches] = useState<MatchSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [scanBanner, setScanBanner] = useState<string | null>(null);

  const [activeMatch, setActiveMatch] = useState<MatchSummary | null>(null);
  const [answers, setAnswers] = useState<VerificationAnswerItem[]>([]);
  const [claimantNote, setClaimantNote] = useState('');
  const [submittingClaim, setSubmittingClaim] = useState(false);

  const loadMatches = useCallback(async () => {
    setLoading(true);
    try {
      const list = await api.getMatches();
      setMatches(list);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load matches.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadMatches();
  }, [loadMatches]);

  const handleRunScan = async () => {
    setScanning(true);
    setError(null);
    setScanBanner(null);
    try {
      const res = await api.runMatchScan();
      setScanBanner(
        `Agent 2 scan complete (${res.ai_mode === 'gemini_hybrid' ? 'Gemini Multimodal Hybrid' : 'Deterministic Metadata'}). Candidate matches: ${res.evaluated_pairs}.`
      );
      await loadMatches();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Match scan failed.');
    } finally {
      setScanning(false);
    }
  };

  const openVerificationModal = (m: MatchSummary) => {
    const qs =
      m.verification_questions.length > 0
        ? m.verification_questions
        : ['Describe unique identifying details that prove ownership of this item.'];
    setAnswers(qs.map((q) => ({ question: q, answer: '' })));
    setClaimantNote('');
    setActiveMatch(m);
  };

  const handleSubmitClaim = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeMatch) return;
    if (answers.some((a) => !a.answer.trim())) {
      setError('Please answer all verification questions.');
      return;
    }

    setSubmittingClaim(true);
    setError(null);
    try {
      await api.createRecoveryRequest({
        match_id: activeMatch.id,
        answers: answers.map((a) => ({
          question: a.question,
          answer: a.answer.trim(),
        })),
        claimant_note: claimantNote.trim() || undefined,
      });
      setActiveMatch(null);
      navigate('/recovery');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to submit verification.');
    } finally {
      setSubmittingClaim(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-display font-bold text-white">AI Match Center</h2>
          <p className="text-sm text-[#A1A1AA]">
            Transparent multimodal &amp; deterministic matching. Confidence scores assist human
            verification and never auto-confirm ownership.
          </p>
        </div>
        <button
          type="button"
          onClick={handleRunScan}
          disabled={scanning}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] hover:from-[#C084FC] hover:to-[#A855F7] disabled:opacity-60 text-white text-xs font-semibold shadow-neon"
        >
          <RefreshCw className={`w-4 h-4 ${scanning ? 'animate-spin' : ''}`} />
          <span>{scanning ? 'Running Agent Pipeline...' : 'Run AI Match Scan'}</span>
        </button>
      </div>

      {scanBanner && (
        <div className="rounded-xl bg-[#A855F7]/15 border border-[#C084FC]/35 px-4 py-3 text-xs text-purple-100 flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-[#C084FC]" />
          <span>{scanBanner}</span>
        </div>
      )}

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
          <SkeletonCard className="h-64" />
          <SkeletonCard className="h-64" />
        </div>
      ) : matches.length === 0 ? (
        <GlassCard className="p-10 text-center space-y-3">
          <Sparkles className="w-8 h-8 text-[#C084FC] mx-auto" />
          <h3 className="text-lg font-display font-semibold text-white">
            No Candidate Matches Found Yet
          </h3>
          <p className="text-sm text-[#A1A1AA] max-w-md mx-auto">
            Matches appear automatically when compatible lost and found reports are submitted by
            different users. Click &ldquo;Run AI Match Scan&rdquo; anytime to re-evaluate active reports.
          </p>
        </GlassCard>
      ) : (
        <div className="space-y-5">
          {matches.map((m) => (
            <MatchCard
              key={m.id}
              match={m}
              onRequestVerification={openVerificationModal}
              onNavigateRecovery={() => navigate('/recovery')}
            />
          ))}
        </div>
      )}

      {/* Ownership Verification Modal */}
      {activeMatch && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Ownership Verification Request"
          className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <GlassCard className="w-full max-w-lg p-6 space-y-5 border-[#C084FC]/40">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-2.5">
                <ShieldQuestion className="w-5 h-5 text-[#C084FC]" />
                <div>
                  <h3 className="font-display font-bold text-lg text-white">
                    Verify Item Ownership
                  </h3>
                  <p className="text-xs text-[#A1A1AA]">
                    Answers are sent privately to the finder for manual review.
                  </p>
                </div>
              </div>
              <button
                type="button"
                aria-label="Close verification modal"
                onClick={() => setActiveMatch(null)}
                className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-[#A1A1AA]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleSubmitClaim} className="space-y-4">
              {answers.map((qa, idx) => (
                <div key={idx}>
                  <label className="block text-xs font-medium text-purple-200 mb-1.5">
                    {idx + 1}. {qa.question}
                  </label>
                  <input
                    type="text"
                    required
                    value={qa.answer}
                    onChange={(e) => {
                      const val = e.target.value;
                      setAnswers((prev) =>
                        prev.map((item, i) => (i === idx ? { ...item, answer: val } : item))
                      );
                    }}
                    placeholder="Enter specific private detail..."
                    className="w-full px-3.5 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/30 text-sm text-white"
                  />
                </div>
              ))}

              <div>
                <label className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                  Additional Note for Finder (Optional)
                </label>
                <textarea
                  rows={2}
                  value={claimantNote}
                  onChange={(e) => setClaimantNote(e.target.value)}
                  placeholder="Preferred safe campus pickup spot or verification offer..."
                  className="w-full px-3.5 py-2 rounded-xl bg-[#0D0B14] border border-purple-500/25 text-sm text-white"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setActiveMatch(null)}
                  className="px-4 py-2 rounded-xl bg-white/5 text-xs font-semibold text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submittingClaim}
                  className="px-5 py-2 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] text-white text-xs font-semibold shadow-neon"
                >
                  {submittingClaim ? 'Submitting...' : 'Submit Private Verification'}
                </button>
              </div>
            </form>
          </GlassCard>
        </div>
      )}
    </div>
  );
};
