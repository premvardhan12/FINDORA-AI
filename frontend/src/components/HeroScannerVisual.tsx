import React from 'react';
import { motion } from 'framer-motion';
import { ShieldCheck, Sparkles, Radar, Lock } from 'lucide-react';
import { useReducedMotionPref } from '../hooks/useReducedMotionPref';

export const HeroScannerVisual: React.FC = () => {
  const reducedMotion = useReducedMotionPref();

  return (
    <div
      className="relative w-full max-w-xl mx-auto min-h-[420px] flex items-center justify-center select-none"
      aria-label="Interactive AI Matching Visualization"
    >
      {/* Ambient pulsing glow behind radar */}
      <div
        aria-hidden="true"
        className="absolute inset-4 rounded-full bg-gradient-to-tr from-[#8B5CF6]/25 via-[#A855F7]/20 to-transparent blur-3xl animate-aurora"
      />

      {/* Concentric scanner rings */}
      <div className="relative w-[320px] h-[320px] sm:w-[380px] sm:h-[380px] flex items-center justify-center">
        <div className="absolute inset-0 rounded-full border border-purple-500/20" />
        <div className="absolute inset-8 rounded-full border border-purple-500/30 border-dashed" />
        <div className="absolute inset-16 rounded-full border border-[#C084FC]/40" />

        {!reducedMotion && (
          <motion.div
            aria-hidden="true"
            animate={{ rotate: 360 }}
            transition={{ duration: 14, repeat: Infinity, ease: 'linear' }}
            className="absolute inset-4 rounded-full"
            style={{
              background:
                'conic-gradient(from 0deg, rgba(168,85,247,0.32) 0deg, rgba(192,132,252,0.06) 65deg, transparent 110deg)',
              maskImage: 'radial-gradient(circle, transparent 22%, black 60%)',
              WebkitMaskImage: 'radial-gradient(circle, transparent 22%, black 60%)',
            }}
          />
        )}

        {/* Center AI Core */}
        <motion.div
          animate={reducedMotion ? undefined : { scale: [1, 1.04, 1] }}
          transition={{ duration: 3.5, repeat: Infinity, ease: 'easeInOut' }}
          className="relative z-10 w-24 h-24 rounded-2xl glass-panel border-[#C084FC]/50 shadow-neon-strong flex flex-col items-center justify-center text-center p-2"
        >
          <Radar className="w-7 h-7 text-[#C084FC] mb-1" />
          <span className="text-[10px] font-mono uppercase tracking-widest text-purple-200">
            Findora AI
          </span>
          <span className="text-[11px] font-semibold text-[#22C55E]">89% Match</span>
        </motion.div>

        {/* Animated SVG connection curves */}
        <svg
          aria-hidden="true"
          viewBox="0 0 380 380"
          className="absolute inset-0 w-full h-full pointer-events-none"
        >
          <motion.path
            d="M 55 88 Q 145 135 190 190"
            fill="none"
            stroke="#C084FC"
            strokeWidth="2"
            strokeDasharray="6 6"
            initial={{ pathLength: 0, opacity: 0.4 }}
            animate={
              reducedMotion
                ? { pathLength: 1, opacity: 0.7 }
                : { pathLength: [0.3, 1, 0.3], opacity: [0.4, 0.95, 0.4] }
            }
            transition={{ duration: 3.6, repeat: Infinity, ease: 'easeInOut' }}
          />
          <motion.path
            d="M 325 292 Q 235 245 190 190"
            fill="none"
            stroke="#8B5CF6"
            strokeWidth="2"
            strokeDasharray="6 6"
            initial={{ pathLength: 0, opacity: 0.4 }}
            animate={
              reducedMotion
                ? { pathLength: 1, opacity: 0.7 }
                : { pathLength: [0.3, 1, 0.3], opacity: [0.4, 0.95, 0.4] }
            }
            transition={{ duration: 3.6, delay: 0.6, repeat: Infinity, ease: 'easeInOut' }}
          />
        </svg>

        {/* Floating Lost Card */}
        <motion.div
          animate={reducedMotion ? undefined : { y: [-6, 6, -6] }}
          transition={{ duration: 5.5, repeat: Infinity, ease: 'easeInOut' }}
          className="absolute -top-2 -left-4 sm:-left-10 z-20 glass-panel rounded-xl p-3.5 w-56 shadow-neon border-purple-400/40"
        >
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded-full bg-[#EF4444]/15 text-[#EF4444] border border-[#EF4444]/30">
              Lost Report
            </span>
            <Sparkles className="w-3.5 h-3.5 text-[#C084FC]" />
          </div>
          <p className="text-xs font-semibold text-white">Sony XM5 Earbuds Case</p>
          <p className="text-[11px] text-[#A1A1AA] mt-0.5">Central Library • Matte Black</p>
        </motion.div>

        {/* Floating Found Card (Privacy Vault) */}
        <motion.div
          animate={reducedMotion ? undefined : { y: [6, -6, 6] }}
          transition={{ duration: 6, repeat: Infinity, ease: 'easeInOut' }}
          className="absolute -bottom-2 -right-4 sm:-right-10 z-20 glass-panel rounded-xl p-3.5 w-60 shadow-neon border-emerald-400/30"
        >
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded-full bg-[#22C55E]/15 text-[#22C55E] border border-[#22C55E]/30">
              Found Vault
            </span>
            <Lock className="w-3.5 h-3.5 text-emerald-300" />
          </div>
          <p className="text-xs font-semibold text-white">Black Wireless Audio Case</p>
          <p className="text-[11px] text-[#A1A1AA] mt-0.5 flex items-center gap-1">
            <ShieldCheck className="w-3 h-3 text-[#C084FC]" />
            Verification Questions Ready
          </p>
        </motion.div>
      </div>
    </div>
  );
};
