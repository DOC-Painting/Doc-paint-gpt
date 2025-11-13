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
      <div className={`relative glass-dark rounded-xl border border-slate-700/50 shadow-lg overflow-hidden ${compact ? 'max-w-3xl mx-auto' : ''}`}>
        <input
          id="prompt-input"
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={disabled}
          placeholder={compact ? 'Tell Ari what you want to accomplish...' : 'Describe what you want to build...'}
          className={`w-full px-4 ${compact ? 'py-4 text-lg sm:text-xl' : 'py-3.5'} pr-24 bg-transparent text-slate-100 placeholder-slate-500 focus:outline-none disabled:opacity-50`}
        />
        <button
          type="submit"
          disabled={disabled || !input.trim()}
          className={`absolute right-2 top-1/2 -translate-y-1/2 px-4 ${compact ? 'py-3 text-base' : 'py-2'} bg-gradient-to-r from-teal-600 to-cyan-600 hover:from-teal-500 hover:to-cyan-500 disabled:from-slate-700 disabled:to-slate-700 disabled:cursor-not-allowed text-white rounded-lg flex items-center gap-2 transition-all shadow-lg teal-glow`}
        >
          <Send className="w-4 h-4" />
        </button>
      </div>
      {!disabled && !compact && (
        <div className="mt-2 flex items-center gap-2 text-xs text-slate-400">
          <Sparkles className="w-3 h-3 text-teal-400" />
          <span>AI agents will design and build your project</span>
        </div>
      )}
    </form>
  );
}
