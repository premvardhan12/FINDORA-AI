import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Radar,
  ShieldCheck,
  Sparkles,
  Lock,
  Cpu,
  ArrowRight,
  SearchX,
  PackageCheck,
  EyeOff,
  CheckCircle2,
  Bot,
  FileCheck2,
} from 'lucide-react';
import { MouseGlow } from '../components/MouseGlow';
import { GlassCard } from '../components/GlassCard';
import { HeroScannerVisual } from '../components/HeroScannerVisual';
import { useAuth } from '../hooks/useAuth';
import { useReducedMotionPref } from '../hooks/useReducedMotionPref';

const WORKFLOW_STEPS = [
  {
    step: '01',
    title: 'Report With Multimodal Precision',
    desc: 'Submit lost or found item details and photos. Uploads are validated, resized, and stripped of EXIF GPS tags.',
    icon: FileCheck2,
  },
  {
    step: '02',
    title: 'Hybrid Gemini + Metadata Analysis',
    desc: 'Agent 1 & Agent 2 combine Gemini multimodal vision with deterministic category, color, location, and timeline guardrails.',
    icon: Cpu,
  },
  {
    step: '03',
    title: 'Private Ownership Verification',
    desc: 'Agent 3 derives non-leading verification questions from confidential found details without leaking answers publicly.',
    icon: EyeOff,
  },
  {
    step: '04',
    title: 'Human-Approved Handover',
    desc: 'The finder reviews claimant answers and explicitly approves handover before safe pickup instructions are shared.',
    icon: ShieldCheck,
  },
];

const DEMO_TESTIMONIALS = [
  {
    quote:
      'Findora AI matched my matte-black laptop sleeve within minutes and used a hidden sticker question so nobody else could claim it.',
    author: 'Maya R.',
    role: 'Engineering Student — Sample Scenario (Demo)',
  },
  {
    quote:
      'As a campus desk coordinator, keeping exact storage lockers private until ownership approval saved us from fraudulent claims.',
    author: 'Daniel K.',
    role: 'Campus Operations — Sample Scenario (Demo)',
  },
  {
    quote:
      'The transparent confidence breakdown clearly explained why two backpacks matched and highlighted key differences to double-check.',
    author: 'Priya S.',
    role: 'Research Fellow — Sample Scenario (Demo)',
  },
];

export const LandingPage: React.FC = () => {
  const { user } = useAuth();
  const reducedMotion = useReducedMotionPref();

  return (
    <div className="min-h-screen bg-[#07070B] bg-cyber-grid text-[#F8FAFC] relative overflow-x-hidden">
      <MouseGlow />

      {/* Top Gradient Glow */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed top-[-180px] left-1/2 -translate-x-1/2 w-[900px] h-[420px] rounded-full bg-gradient-to-b from-[#A855F7]/20 via-[#8B5CF6]/10 to-transparent blur-3xl"
      />

      {/* Navbar */}
      <header className="sticky top-0 z-30 bg-[#07070B]/80 backdrop-blur-xl border-b border-purple-500/20">
        <div className="max-w-7xl mx-auto px-4 sm:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#A855F7] to-[#8B5CF6] flex items-center justify-center shadow-neon">
              <Radar className="w-5 h-5 text-white" />
            </div>
            <span className="font-display font-bold text-lg tracking-wide text-white">
              FINDORA <span className="text-[#C084FC]">AI</span>
            </span>
          </Link>

          <nav className="hidden md:flex items-center gap-7 text-sm text-[#A1A1AA]">
            <a href="#how-it-works" className="hover:text-white transition-colors">
              How It Works
            </a>
            <a href="#ai-tech" className="hover:text-white transition-colors">
              AI Matching Tech
            </a>
            <a href="#security" className="hover:text-white transition-colors">
              Security &amp; Privacy
            </a>
            <a href="#testimonials" className="hover:text-white transition-colors">
              Scenarios
            </a>
          </nav>

          <div className="flex items-center gap-3">
            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] text-white text-sm font-semibold shadow-neon hover:shadow-neon-strong transition-all"
              >
                <span>Open Command Center</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/auth"
                  className="text-sm font-medium text-[#A1A1AA] hover:text-white px-3 py-2 transition-colors"
                >
                  Sign In
                </Link>
                <Link
                  to="/auth?mode=register"
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] text-white text-sm font-semibold shadow-neon hover:shadow-neon-strong transition-all"
                >
                  <span>Get Started</span>
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="relative z-10">
        {/* Hero Section */}
        <section className="max-w-7xl mx-auto px-4 sm:px-8 pt-14 pb-20 lg:pt-20 lg:pb-28">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            <motion.div
              initial={reducedMotion ? undefined : { opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45 }}
              className="lg:col-span-6 space-y-6"
            >
              <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#A855F7]/15 border border-[#C084FC]/35 text-xs font-medium text-[#C084FC]">
                <Sparkles className="w-3.5 h-3.5" />
                <span>Lost Something? Let Intelligence Find It.</span>
              </div>

              <h1 className="font-display font-bold text-4xl sm:text-5xl xl:text-6xl leading-[1.08] tracking-tight text-white">
                WHAT&apos;S LOST CAN BE{' '}
                <span className="bg-gradient-to-r from-[#C084FC] via-[#A855F7] to-[#8B5CF6] bg-clip-text text-transparent">
                  FOUND.
                </span>
              </h1>

              <p className="text-base sm:text-lg text-[#A1A1AA] max-w-xl leading-relaxed">
                An intelligent recovery network connecting lost belongings with the people
                searching for them. Powered by multimodal Gemini analysis, deterministic
                verification, and privacy-first ownership checks.
              </p>

              <div className="flex flex-wrap items-center gap-3.5 pt-2">
                <Link
                  to="/report-lost"
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] hover:from-[#C084FC] hover:to-[#A855F7] text-white text-sm font-semibold shadow-neon transition-all"
                >
                  <SearchX className="w-4 h-4" />
                  <span>Report Lost Item</span>
                </Link>
                <Link
                  to="/report-found"
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-[#0D0B14] hover:bg-purple-500/15 border border-purple-500/40 text-white text-sm font-semibold transition-all"
                >
                  <PackageCheck className="w-4 h-4 text-[#C084FC]" />
                  <span>Report Found Item</span>
                </Link>
                <Link
                  to="/matches"
                  className="inline-flex items-center gap-2 px-4 py-3 rounded-xl bg-white/5 hover:bg-white/10 border border-white/15 text-purple-200 text-sm font-medium transition-all"
                >
                  <Sparkles className="w-4 h-4 text-[#C084FC]" />
                  <span>Explore AI Matches</span>
                </Link>
              </div>
            </motion.div>

            <div className="lg:col-span-6">
              <HeroScannerVisual />
            </div>
          </div>
        </section>

        {/* How It Works */}
        <section id="how-it-works" className="max-w-7xl mx-auto px-4 sm:px-8 py-16">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <span className="text-xs font-mono uppercase tracking-widest text-[#C084FC]">
              Controlled Agentic Recovery
            </span>
            <h2 className="font-display font-bold text-3xl sm:text-4xl text-white mt-2">
              How Findora AI Recovers Belongings Safely
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-5">
            {WORKFLOW_STEPS.map((item) => {
              const Icon = item.icon;
              return (
                <GlassCard key={item.step} className="p-6 space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="w-11 h-11 rounded-xl bg-[#A855F7]/15 border border-[#A855F7]/30 flex items-center justify-center">
                      <Icon className="w-5 h-5 text-[#C084FC]" />
                    </div>
                    <span className="font-mono text-xs text-purple-300/80">{item.step}</span>
                  </div>
                  <h3 className="font-display font-semibold text-lg text-white">{item.title}</h3>
                  <p className="text-sm text-[#A1A1AA] leading-relaxed">{item.desc}</p>
                </GlassCard>
              );
            })}
          </div>
        </section>

        {/* AI Matching Tech & 5 Agents */}
        <section id="ai-tech" className="max-w-7xl mx-auto px-4 sm:px-8 py-16">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-5 space-y-5">
              <span className="text-xs font-mono uppercase tracking-widest text-[#C084FC]">
                Multimodal Intelligence
              </span>
              <h2 className="font-display font-bold text-3xl text-white">
                AI Matching With Guardrails — Never Blind Trust
              </h2>
              <p className="text-sm text-[#A1A1AA] leading-relaxed">
                Findora AI pairs Google Gemini multimodal vision with deterministic category,
                color-palette, brand, geographic, and chronological validation. Every match shows
                transparent evidence and explicitly requires human verification before ownership
                is confirmed.
              </p>
              <ul className="space-y-2.5 text-sm text-[#F8FAFC]">
                {[
                  'Agent 1: Item Analysis Agent extracts visual attributes & RGB palettes',
                  'Agent 2: Matching Agent blends AI & deterministic confidence guardrails',
                  'Agent 3: Verification Agent crafts non-leading ownership questions',
                  'Agent 4 & 5: Notification Agent + Human-gated Recovery Coordinator',
                ].map((line) => (
                  <li key={line} className="flex items-start gap-2.5">
                    <CheckCircle2 className="w-4 h-4 text-[#22C55E] shrink-0 mt-0.5" />
                    <span>{line}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="lg:col-span-7">
              <GlassCard className="p-6 space-y-4 border-[#A855F7]/30">
                <div className="flex items-center justify-between border-b border-white/10 pb-3">
                  <div className="flex items-center gap-2 text-xs font-mono text-[#C084FC]">
                    <Bot className="w-4 h-4" />
                    <span>SAMPLE_STRUCTURED_MATCH_OUTPUT.JSON</span>
                  </div>
                  <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-[#22C55E]/15 text-[#22C55E]">
                    Schema Validated
                  </span>
                </div>
                <pre className="text-xs font-mono text-purple-100 bg-[#07070B]/80 rounded-xl p-4 overflow-x-auto leading-relaxed">
{`{
  "match_status": "potential_match",
  "visual_similarity": "high",
  "description_similarity": "high",
  "location_proximity": "medium",
  "time_proximity": "high",
  "deterministic_score": 84,
  "confidence_score": 89,
  "recommended_action": "request_owner_verification",
  "human_approval_required": true
}`}
                </pre>
              </GlassCard>
            </div>
          </div>
        </section>

        {/* Security & Privacy */}
        <section id="security" className="max-w-7xl mx-auto px-4 sm:px-8 py-16">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <span className="text-xs font-mono uppercase tracking-widest text-[#C084FC]">
              Zero-Leak Architecture
            </span>
            <h2 className="font-display font-bold text-3xl text-white mt-2">
              Engineered Like a Security Operations Platform
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {[
              {
                icon: Lock,
                title: 'Confidential Found-Item Vault',
                desc: 'Distinguishing marks, exact storage lockers, and raw found-item photos are withheld from public feeds to stop fraudulent claims.',
              },
              {
                icon: ShieldCheck,
                title: 'EXIF Metadata Stripping',
                desc: 'Every uploaded photo is decoded, validated against magic bytes, resized cleanly, and re-encoded with zero GPS or device EXIF tags.',
              },
              {
                icon: EyeOff,
                title: 'Server-Side Token & IDOR Guards',
                desc: 'Firebase ID tokens are verified server-side on every API call. Strict ownership checks enforce least-privilege access across all records.',
              },
            ].map((sec) => {
              const Icon = sec.icon;
              return (
                <GlassCard key={sec.title} className="p-6 space-y-3">
                  <Icon className="w-6 h-6 text-[#C084FC]" />
                  <h3 className="font-display font-semibold text-lg text-white">{sec.title}</h3>
                  <p className="text-sm text-[#A1A1AA] leading-relaxed">{sec.desc}</p>
                </GlassCard>
              );
            })}
          </div>
        </section>

        {/* Architecture Capabilities (Honest Metrics — No Fake Live Counters) */}
        <section className="max-w-7xl mx-auto px-4 sm:px-8 py-12">
          <GlassCard className="p-8 grid grid-cols-2 lg:grid-cols-4 gap-6 text-center">
            {[
              { value: '5 Agents', label: 'Controlled Orchestration Pipeline' },
              { value: '8 Categories', label: 'Structured Item Classification' },
              { value: 'EXIF = 0', label: 'GPS & Device Metadata Stripped' },
              { value: '100%', label: 'Human Approval Before Handover' },
            ].map((stat) => (
              <div key={stat.label}>
                <div className="font-display font-bold text-2xl sm:text-3xl text-[#C084FC]">
                  {stat.value}
                </div>
                <div className="text-xs text-[#A1A1AA] mt-1">{stat.label}</div>
              </div>
            ))}
          </GlassCard>
        </section>

        {/* Demo Testimonials (Clearly Marked) */}
        <section id="testimonials" className="max-w-7xl mx-auto px-4 sm:px-8 py-16">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
            <div>
              <span className="text-xs font-mono uppercase tracking-widest text-[#C084FC]">
                Demo Showcase
              </span>
              <h2 className="font-display font-bold text-3xl text-white mt-1">
                Recovery Scenarios
              </h2>
            </div>
            <span className="text-xs px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-300 self-start sm:self-auto">
              Illustrative Demo Testimonials (Fictional Sample Scenarios)
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {DEMO_TESTIMONIALS.map((t) => (
              <GlassCard key={t.author} className="p-6 flex flex-col justify-between space-y-4">
                <p className="text-sm text-[#F8FAFC] leading-relaxed">&ldquo;{t.quote}&rdquo;</p>
                <div className="pt-3 border-t border-white/10">
                  <div className="text-sm font-semibold text-white">{t.author}</div>
                  <div className="text-xs text-[#A1A1AA]">{t.role}</div>
                </div>
              </GlassCard>
            ))}
          </div>
        </section>
      </main>

      <footer className="relative z-10 border-t border-purple-500/20 bg-[#0D0B14]/80 py-8 px-4 sm:px-8">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#A1A1AA]">
          <div className="flex items-center gap-2">
            <Radar className="w-4 h-4 text-[#C084FC]" />
            <span className="font-semibold text-white">FINDORA AI</span>
            <span>— Lost Something? Let Intelligence Find It.</span>
          </div>
          <div>Built with FastAPI, React, Gemini Multimodal AI &amp; Firebase Security</div>
        </div>
      </footer>
    </div>
  );
};
