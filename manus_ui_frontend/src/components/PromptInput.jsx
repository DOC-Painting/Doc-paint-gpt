import { useState } from 'react';
import { Send, Sparkles } from 'lucide-react';

export default function PromptInput({ onSend, disabled, compact = false }) {
  const [input, setInput] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim() && !disabled) {
      onSend(input);
      setInput('');
    }
  };

  return (
    <form onSubmit={handleSubmit} className="relative w-full">
      <div className={`relative neo-pressed rounded-2xl overflow-hidden backdrop-blur-sm ${compact ? 'max-w-3xl mx-auto' : ''}`}>
        <input
          id="prompt-input"
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={disabled}
          placeholder={compact ? 'Tell me what you want to accomplish...' : 'Describe what you want to build...'}
          className={`w-full px-6 ${compact ? 'py-5 text-lg sm:text-xl' : 'py-4'} pr-20 bg-transparent text-slate-100 placeholder-slate-500 focus:outline-none disabled:opacity-50`}
        />
        <button
          type="submit"
          disabled={disabled || !input.trim()}
          className={`absolute right-3 top-1/2 -translate-y-1/2 ${compact ? 'w-12 h-12' : 'w-10 h-10'} rounded-xl bg-gradient-to-r from-teal-600 to-cyan-600 hover:from-teal-500 hover:to-cyan-500 disabled:from-slate-700 disabled:to-slate-700 disabled:cursor-not-allowed text-white flex items-center justify-center transition-all shadow-lg teal-glow`}
        >
          <Send className={compact ? 'w-5 h-5' : 'w-4 h-4'} />
        </button>
      </div>
      {!disabled && !compact && (
        <div className="mt-3 flex items-center justify-center gap-2 text-xs text-slate-400">
          <Sparkles className="w-3 h-3 text-teal-400 animate-pulse" />
          <span>AI will research, plan, and build your project</span>
        </div>
      )}
    </form>
  );
}
