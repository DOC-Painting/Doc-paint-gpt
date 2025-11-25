import { useState } from 'react';
import { Brain, ChevronDown, ChevronRight, Sparkles } from 'lucide-react';

export default function SequentialThinking({ thinkingSteps = [] }) {
  const [expanded, setExpanded] = useState(true);

  const latestStep = thinkingSteps[thinkingSteps.length - 1] ?? {};
  const totalThoughts = latestStep.total_thoughts ?? thinkingSteps.length;
  const currentThought = latestStep.thought_number ?? thinkingSteps.length;

  if (!thinkingSteps || thinkingSteps.length === 0) {
    return null;
  }

  return (
    <div className="mt-4 px-3 pb-4">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between text-xs text-slate-300 uppercase tracking-wider mb-3 font-semibold hover:text-emerald-300 transition-all p-3 rounded-xl neo-raised hover:neo-pressed"
      >
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center justify-center w-8 h-8 rounded-xl bg-emerald-500/20 text-emerald-300">
            <Brain className="w-4 h-4" />
          </span>
          <div className="flex flex-col items-start">
            <span className="leading-none">Sequential Thinking</span>
            <span className="text-[10px] font-normal text-slate-500 normal-case">
              {currentThought}/{totalThoughts} steps
            </span>
          </div>
        </div>
        <div className="flex items-center gap-2 text-emerald-300 text-[11px] font-medium">
          <Sparkles className="w-3 h-3" />
          {thinkingSteps.length}
          {expanded ? (
            <ChevronDown className="w-3 h-3 text-slate-500" />
          ) : (
            <ChevronRight className="w-3 h-3 text-slate-500" />
          )}
        </div>
      </button>

      {expanded && (
        <div className="space-y-3 max-h-72 overflow-y-auto pr-1">
          {thinkingSteps.map((step, idx) => {
            const stepNumber = step.thought_number ?? idx + 1;
            const total = step.total_thoughts ?? totalThoughts;
            const isLatest = idx === thinkingSteps.length - 1;

            return (
              <div key={idx} className="relative pl-6">
                {idx !== thinkingSteps.length - 1 && (
                  <span className="absolute left-2 top-6 bottom-0 w-px bg-gradient-to-b from-emerald-400/40 via-emerald-400/10 to-transparent" />
                )}

                <span
                  className={`absolute left-0 top-2 w-5 h-5 rounded-full border flex items-center justify-center text-[10px] font-semibold transition-colors ${
                    isLatest
                      ? 'bg-emerald-500 text-slate-900 border-emerald-400'
                      : 'bg-slate-800/80 text-emerald-300 border-slate-600/60'
                  }`}
                >
                  {stepNumber}
                </span>

                <div
                  className={`rounded-xl border text-xs p-4 transition-all backdrop-blur-sm ${
                    isLatest
                      ? 'neo-raised border-emerald-400/40 shadow-[0_0_20px_-8px_rgba(16,185,129,0.8)]'
                      : 'neo-pressed border-slate-700/60'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-[11px] text-slate-400 mb-2">
                    <span className="font-semibold tracking-wide text-slate-200">
                      Step {stepNumber}
                      <span className="ml-1 font-normal text-slate-400">of {total}</span>
                    </span>
                    {step.session_id && (
                      <span className="uppercase text-[9px] bg-slate-900/40 border border-slate-700/70 rounded px-2 py-0.5 tracking-[0.2em] text-slate-500">
                        {step.session_id.slice(0, 8)}
                      </span>
                    )}
                  </div>
                  <div className="text-slate-200 whitespace-pre-wrap break-words leading-relaxed">
                    {step.content}
                  </div>
                  {step.timestamp && (
                    <div className="text-[10px] text-slate-500 mt-2">
                      {new Date(step.timestamp).toLocaleTimeString()}
                    </div>
                  )}
                  {step.next_thought_needed === false && (
                    <div className="mt-2 inline-flex items-center gap-1 text-[10px] font-medium text-emerald-300 bg-emerald-500/10 border border-emerald-500/20 rounded-full px-2 py-0.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                      Ready for synthesis
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}