export default function MessageList({ messages }) {
  return (
    <div className="space-y-3">
      {messages.map((msg, idx) => {
        // Special styling for sequential thinking messages
        const isSequentialThinking = msg.phase === 'sequential_thinking';
        
        return (
          <div key={idx} className="flex flex-col gap-1">
            <div className="text-xs text-slate-400 font-medium">
              {msg.agent === 'user' ? 'You' : msg.agent}
              {msg.phase && !isSequentialThinking && <span className="ml-2 text-teal-400">({msg.phase})</span>}
            </div>
            <div className={`p-3.5 rounded-xl shadow-md text-sm ${
              msg.agent === 'user'
                ? 'bg-gradient-to-r from-teal-600 to-cyan-600 text-white ml-auto max-w-[80%]'
                : isSequentialThinking
                  ? 'bg-gradient-to-r from-emerald-500/10 to-emerald-600/10 border border-emerald-500/30 text-emerald-100 mr-auto max-w-[80%]'
                  : 'glass-dark border border-slate-700/50 text-slate-100 mr-auto max-w-[80%]'
            }`}>
              {isSequentialThinking && (
                <div className="flex items-center gap-2 mb-2 text-xs font-semibold text-emerald-300">
                  <span className="w-5 h-5 rounded-full bg-emerald-500/20 flex items-center justify-center">
                    🧠
                  </span>
                  Sequential Thinking
                </div>
              )}
              <div className="whitespace-pre-wrap break-words">
                {msg.content}
              </div>
              {msg.streaming && (
                <div className="mt-2 text-xs text-slate-400 animate-pulse">…streaming</div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
