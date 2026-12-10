import React from 'react';
import { Bot, CheckCircle2, Clock } from 'lucide-react';
import type { AgentExecutionStep } from '../types';

export const AgentPipelineViz: React.FC<{ steps: AgentExecutionStep[] }> = ({ steps }) => {
  if (!steps.length) return null;
  return (
    <div className="mt-4 pt-4 border-t border-white/10 space-y-2.5">
      <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#C084FC]">
        <Bot className="w-4 h-4" />
        <span>Orchestrated Agent Execution Trace</span>
      </div>
      <div className="space-y-2">
        {steps.map((s, idx) => (
          <div
            key={`${s.agent_name}-${idx}`}
            className="flex items-start justify-between gap-3 rounded-xl bg-[#0D0B14]/90 border border-purple-500/15 px-3.5 py-2.5 text-xs"
          >
            <div className="flex items-start gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-[#22C55E] shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold text-[#F8FAFC]">{s.agent_name}</p>
                <p className="text-[#A1A1AA] mt-0.5">{s.summary}</p>
              </div>
            </div>
            <div className="flex items-center gap-1 text-[11px] font-mono text-purple-300 shrink-0">
              <Clock className="w-3 h-3" />
              <span>{s.duration_ms}ms</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
