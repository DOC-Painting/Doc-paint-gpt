import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { AnimatePresence, motion, MotionConfig } from 'framer-motion';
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
  sequentialThinkingSteps = [],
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
  compactInput = false,
  currentView,
  humanInputRequest,
  onSubmitHumanInput
}) {
  const isAgentWorking = phase === 'design' || phase === 'build' || phase === 'researching';
  const scrollRef = useRef(null);
  const [autoScroll, setAutoScroll] = useState(true);
  const [showScrollHint, setShowScrollHint] = useState(false);

  const cardVariants = {
    initial: { opacity: 0, y: 16, scale: 0.98 },
    animate: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.32, ease: 'easeOut' } },
    exit: { opacity: 0, y: -12, scale: 0.97, transition: { duration: 0.22, ease: 'easeIn' } }
  };

  // Auto-scroll to bottom when messages change
  useLayoutEffect(() => {
    if (!autoScroll || !scrollRef.current) return;

    const node = scrollRef.current;
    node.scrollTop = node.scrollHeight;
  }, [messages, planSteps, researchProgress, evidenceTimeline, autoScroll]);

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
    <MotionConfig transition={{ duration: 0.32, ease: 'easeOut' }}>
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

              {/* Research progress moved to sidebar - no longer displayed in main chat */}

              <AnimatePresence>
                {evidenceTimeline.length > 0 && (
                  <motion.div
                    key="evidence-timeline"
                    variants={cardVariants}
                    initial="initial"
                    animate="animate"
                    exit="exit"
                    className="glass-panel px-4 py-3 text-xs text-high-contrast"
                  >
                    <div className="text-sm font-semibold text-high-contrast flex items-center gap-2 mb-2">
                      <span className="text-lg">📚</span> Evidence Collected
                    </div>
                    <ul className="space-y-1">
                      {evidenceTimeline.slice(-3).map((evidence, idx) => (
                        <li key={idx} className="flex justify-between">
                          <span>{evidence.evidence_type}</span>
                          <span className="text-white">{evidence.domain}</span>
                        </li>
                      ))}
                    </ul>
                  </motion.div>
                )}
              </AnimatePresence>

              <AnimatePresence>
                {researchWarnings.length > 0 && (
                  <motion.div
                    key="research-warnings"
                    variants={cardVariants}
                    initial="initial"
                    animate="animate"
                    exit="exit"
                    className="glass-panel px-4 py-3 text-xs text-high-contrast"
                  >
                    <div className="text-sm font-semibold text-high-contrast flex items-center gap-2 mb-2">
                      <span className="text-lg">⚠️</span> Research warnings
                    </div>
                    <ul className="list-disc list-inside space-y-1 marker:text-white">
                      {researchWarnings.slice(-4).map((warning, idx) => (
                        <li key={idx}>{warning.message}</li>
                      ))}
                    </ul>
                  </motion.div>
                )}
              </AnimatePresence>

              <AnimatePresence>
                {isAgentWorking && (
                  <motion.div
                    key="live-plan"
                    variants={cardVariants}
                    initial="initial"
                    animate="animate"
                    exit="exit"
                    className="glass-panel"
                  >
                    <LivePlan steps={planSteps} />
                  </motion.div>
                )}
              </AnimatePresence>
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
              className="absolute left-1/4 -translate-x-1/2 bottom-20 px-3 py-1.5 rounded-full text-xs font-medium neo-raised text-high-contrast hover:neo-pressed transition"
            >
              Jump to latest
            </button>
          )}
        </div>

        {/* Browser events sidebar */}
        <BrowserEventsSidebar
          events={browserEvents}
          researchProgress={researchProgress}
          evidenceTimeline={evidenceTimeline}
          citationSnapshot={citationSnapshot}
          strategyPrompt={strategyPrompt}
          researchWarnings={researchWarnings}
          currentView={currentView}
          sequentialThinkingSteps={sequentialThinkingSteps}
        />
      </div>
      <div className="p-4 border-t border-white/10 space-y-3">
        {!pendingBuild && canRequestBuild && (
          <button
            className="w-full px-4 py-3 rounded-xl text-sm font-semibold text-high-contrast neo-raised hover:neo-pressed transition"
            onClick={onRequestBuild}
          >
            Explore build plan options →
          </button>
        )}

        {pendingBuild && (
          <div className="glass-panel p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
              <div className="text-sm font-semibold text-high-contrast flex items-center gap-2">
                <span className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse"></span>
                Ready to generate a build plan?
              </div>
              <p className="text-xs text-subtle mt-1">
                Confirm to launch the full Manus agent workflow. You can cancel to refine the request or gather more info first.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                className="px-4 py-2 rounded-lg text-xs font-medium neo-raised text-subtle hover:text-high-contrast transition"
                onClick={onCancelBuild}
              >
                Not yet
              </button>
              <button
                className="px-4 py-2 rounded-lg text-xs font-semibold neo-pressed text-high-contrast transition"
                onClick={onStartBuild}
              >
                Yes, generate plan
              </button>
            </div>
          </div>
        )}

        {humanInputRequest ? (
          <div className="glass-panel p-4 border-l-4 border-amber-400">
            <div className="text-sm font-semibold text-high-contrast mb-2 flex items-center gap-2">
              <span className="text-lg">👤</span> Human Input Required
            </div>
            <div className="text-sm text-slate-300 mb-3">{humanInputRequest.question}</div>
            <PromptInput
              onSend={onSubmitHumanInput}
              placeholder="Type your answer here..."
              buttonText="Submit Answer"
            />
          </div>
        ) : (
          <PromptInput onSend={onSendPrompt} disabled={isAgentWorking || isProcessing} />
        )}
      </div>
      </div>
    </MotionConfig>
  );
}
