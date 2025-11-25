export default function MessageList({ messages }) {
  // Helper to determine activity type and get appropriate styling
  const getActivityStyle = (msg) => {
    const content = msg.content || '';
    
    // File operations - BLUE
    if (content.startsWith('📝 Updated') || content.startsWith('➕ Appended')) {
      return { type: 'file', color: 'text-blue-300', bgClass: 'bg-blue-500/10 border-blue-500/30' };
    }
    // Tool execution - VIOLET
    if (content.startsWith('🔧 Using')) {
      return { type: 'tool', color: 'text-violet-300', bgClass: 'bg-violet-500/10 border-violet-500/30' };
    }
    // Browser/Research - CYAN
    if (content.startsWith('📊') || content.startsWith('📚') || msg.phase === 'researching') {
      return { type: 'research', color: 'text-cyan-300', bgClass: 'bg-cyan-500/10 border-cyan-500/30' };
    }
    // Build/Plan - ORANGE
    if (content.startsWith('📋') || msg.phase === 'build') {
      return { type: 'build', color: 'text-orange-300', bgClass: 'bg-orange-500/10 border-orange-500/30' };
    }
    // Error - RED
    if (content.startsWith('❌') || msg.phase === 'error') {
      return { type: 'error', color: 'text-red-300', bgClass: 'bg-red-500/10 border-red-500/30' };
    }
    // Success/Complete - YELLOW
    if (content.startsWith('✅')) {
      return { type: 'success', color: 'text-yellow-300', bgClass: 'bg-yellow-500/10 border-yellow-500/30' };
    }
    
    return { type: 'default', color: 'text-slate-300', bgClass: 'glass-dark border-slate-700/50' };
  };

  return (
    <div className="space-y-3">
      {messages.map((msg, idx) => {
        // Special styling for sequential thinking messages
        const isSequentialThinking = msg.phase === 'sequential_thinking';
        const isSystemMessage = msg.agent === 'System';
        const activityStyle = isSystemMessage ? getActivityStyle(msg) : null;
        
        return (
          <div key={idx} className="flex flex-col gap-1">
            <div className="text-xs text-slate-400 font-medium">
              {msg.agent === 'user' ? 'You' : msg.agent}
              {msg.phase && !isSequentialThinking && (
                <span className={`ml-2 ${activityStyle?.color || 'text-teal-400'}`}>
                  ({msg.phase})
                </span>
              )}
            </div>
            <div className={`p-4 rounded-2xl shadow-lg text-sm backdrop-blur-sm ${
              msg.agent === 'user'
                ? 'bg-gradient-to-r from-teal-600 to-cyan-600 text-white ml-auto max-w-[80%] neo-raised'
                : isSequentialThinking
                  ? 'neo-pressed border border-emerald-500/30 text-emerald-100 mr-auto max-w-[80%]'
                  : isSystemMessage && activityStyle
                  ? `neo-pressed ${activityStyle.bgClass} border mr-auto max-w-[80%] ${activityStyle.color}`
                  : 'neo-pressed border border-slate-700/50 text-slate-100 mr-auto max-w-[80%]'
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
              {msg.tools_used && msg.tools_used.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1">
                  {msg.tools_used.map((tool, i) => (
                    <span key={i} className="text-[10px] px-2 py-0.5 rounded-full bg-white/10 text-slate-400">
                      {tool}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
