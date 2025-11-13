import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import MessageList from './MessageList';
import LivePlan from './LivePlan';
import PromptInput from './PromptInput';
import BrowserEventsSidebar from './BrowserEventsSidebar';

export default function ChatView({
  messages,
  browserEvents = [],
  researchProgress = [],
  evidenceTimeline = [],
  citationSnapshot,
  strategyPrompt,
  researchWarnings = [],
  planSteps,
  phase,
  onSendPrompt,
  isProcessing,
  error,
  pendingBuild = false,
  onStartBuild,
  onCancelBuild,
  onRequestBuild,
  canRequestBuild = false,
  compactInput = false
}) {
  const isAgentWorking = phase === 'design' || phase === 'build';
  const scrollRef = useRef(null);
  const [autoScroll, setAutoScroll] = useState(true);
  const [showScrollHint, setShowScrollHint] = useState(false);

  // Auto-scroll to bottom when messages change
  useLayoutEffect(() => {
    if (!autoScroll || !scrollRef.current) return;

    const node = scrollRef.current;
    node.scrollTop = node.scrollHeight;
  }, [messages, planSteps, autoScroll]);

  useEffect(() => {
    const node = scrollRef.current;
    if (!node) return;

    const handleScroll = () => {
      const { scrollTop, scrollHeight, clientHeight } = node;
      const distanceFromBottom = scrollHeight - (scrollTop + clientHeight);
      const nearBottom = distanceFromBottom <= 48;

      setAutoScroll(nearBottom);
      setShowScrollHint(!nearBottom);
    };

    node.addEventListener('scroll', handleScroll, { passive: true });
    return () => {
      node.removeEventListener('scroll', handleScroll);
    };
  }, []);

  // Re-enable auto-scroll when switching back to conversation phase
  useEffect(() => {
    if (!isAgentWorking) {
      setAutoScroll(true);
    }
  }, [isAgentWorking]);

  if (compactInput) {
    return (
      <div className="flex flex-col items-center w-full gap-6">
        {error && (
          <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-4 max-w-md text-center w-full">
            <div className="text-red-400 mb-2">❌ Error</div>
            <div className="text-slate-300 text-sm">{error}</div>
          </div>
        )}
        <PromptInput onSend={onSendPrompt} disabled={isProcessing} compact />
      </div>
    );
  }

  // Show error state if present
  if (error) {
    return (
      <div className="h-full flex flex-col bg-transparent">
        <div className="flex-1 overflow-y-auto p-4 flex flex-col items-center justify-center">
          <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-4 max-w-md text-center">
            <div className="text-red-400 mb-2">❌ Error</div>
            <div className="text-slate-300 text-sm">{error}</div>
          </div>
        </div>
        <div className="p-4 border-t border-slate-700/50">
          <PromptInput onSend={onSendPrompt} disabled={isAgentWorking} />
        </div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col bg-transparent min-h-0">
      <div className="relative flex-1 min-h-0 flex">
        {/* Main message area */}
        <div className="flex-1 min-w-0 flex flex-col">
          <div
            ref={scrollRef}
            className="flex-1 overflow-y-auto p-4"
          >
            <div className="space-y-4">
              <MessageList messages={messages} />
              {researchWarnings.length > 0 && (
                <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 text-xs text-amber-100 p-3 space-y-1">
                  <div className="text-sm font-semibold text-amber-200 flex items-center gap-2">
                    <span className="text-lg">⚠️</span> Research warnings
                  </div>
                  <ul className="list-disc list-inside space-y-1">
                    {researchWarnings.slice(-4).map((warning, idx) => (
                      <li key={idx}>{warning.message}</li>
                    ))}
                  </ul>
                </div>
              )}
              {isAgentWorking && <LivePlan steps={planSteps} />}
            </div>
          </div>

          {showScrollHint && (
            <button
              type="button"
              onClick={() => {
                if (!scrollRef.current) return;
                const node = scrollRef.current;
                node.scrollTo({ top: node.scrollHeight, behavior: 'smooth' });
                setAutoScroll(true);
                setShowScrollHint(false);
              }}
              className="absolute left-1/4 -translate-x-1/2 bottom-20 px-3 py-1.5 rounded-full text-xs font-medium bg-teal-500 text-slate-900 shadow-lg hover:bg-teal-400 transition"
            >
              Jump to latest
            </button>
          )}
        </div>

        {/* Browser events sidebar */}
        <BrowserEventsSidebar events={browserEvents} />
      </div>
      <div className="p-4 border-t border-slate-700/50 space-y-3">
        {!pendingBuild && canRequestBuild && (
          <button
            className="w-full px-4 py-3 rounded-xl text-sm font-semibold text-slate-900 bg-emerald-400 hover:bg-emerald-300 transition shadow-lg"
            onClick={onRequestBuild}
          >
            Explore build plan options →
          </button>
        )}

        {pendingBuild && (
          <div className="glass border border-emerald-500/30 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
              <div className="text-sm font-semibold text-white flex items-center gap-2">
                <span className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse"></span>
                Ready to generate a build plan?
              </div>
              <p className="text-xs text-slate-300 mt-1">
                Confirm to launch the full Manus agent workflow. You can cancel to refine the request or gather more info first.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                className="px-4 py-2 rounded-lg text-xs font-medium bg-slate-700/70 text-slate-200 hover:bg-slate-600/70 transition"
                onClick={onCancelBuild}
              >
                Not yet
              </button>
              <button
                className="px-4 py-2 rounded-lg text-xs font-semibold bg-emerald-500 text-slate-900 hover:bg-emerald-400 transition shadow-lg"
                onClick={onStartBuild}
              >
                Yes, generate plan
              </button>
            </div>
          </div>
        )}

        <PromptInput onSend={onSendPrompt} disabled={isAgentWorking || isProcessing} />
      </div>
    </div>
  );
}
