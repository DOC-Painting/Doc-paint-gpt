import { useEffect, useRef } from 'react';
import MessageList from './MessageList';
import LivePlan from './LivePlan';
import PromptInput from './PromptInput';

export default function ChatView({ messages, planSteps, phase, onSendPrompt }) {
  const isAgentWorking = phase === 'design' || phase === 'build';
  const scrollRef = useRef(null);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, planSteps]);

  return (
    <div className="h-full flex flex-col bg-transparent">
      <div 
        ref={scrollRef}
        className="flex-1 overflow-y-auto p-4 flex flex-col justify-end"
      >
        <div className="space-y-4">
          <MessageList messages={messages} />
          {isAgentWorking && <LivePlan steps={planSteps} />}
        </div>
      </div>
      <div className="p-4 border-t border-slate-700/50">
        <PromptInput onSend={onSendPrompt} disabled={isAgentWorking} />
      </div>
    </div>
  );
}
