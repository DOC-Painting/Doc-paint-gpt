import { useState } from 'react';
import { MessageSquare, Send } from 'lucide-react';

export default function HumanInputModal({ request, onSubmit }) {
  const [answer, setAnswer] = useState('');

  if (!request) return null;

  const handleSubmit = (e) => {
    e.preventDefault();
    if (answer.trim()) {
      onSubmit(answer);
      setAnswer('');
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="glass-dark rounded-2xl border border-teal-500/50 shadow-2xl max-w-2xl w-full p-6 flex flex-col gap-6">
        
        {/* Header */}
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center shadow-lg shadow-teal-500/20">
            <MessageSquare className="w-6 h-6 text-white" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-slate-100">
              Input Required
            </h2>
            <p className="text-sm text-slate-400">
              The agent needs your input to proceed
            </p>
          </div>
        </div>

        {/* Question */}
        <div className="glass rounded-xl p-5 border border-slate-700/50 bg-slate-800/30">
          <h3 className="text-teal-400 text-sm font-semibold mb-2 uppercase tracking-wider">
            Question
          </h3>
          <p className="text-slate-200 text-lg leading-relaxed">
            {request.question}
          </p>
        </div>

        {/* Input Form */}
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div>
            <label htmlFor="answer" className="block text-sm font-medium text-slate-400 mb-2">
              Your Answer
            </label>
            <textarea
              id="answer"
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              className="w-full h-32 bg-black/30 border border-slate-700 rounded-xl p-4 text-slate-200 focus:border-teal-500 focus:ring-1 focus:ring-teal-500 outline-none resize-none transition-all placeholder:text-slate-600"
              placeholder="Type your response here..."
              autoFocus
              required
            />
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={!answer.trim()}
              className="px-6 py-3 bg-gradient-to-r from-teal-600 to-cyan-600 hover:from-teal-500 hover:to-cyan-500 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-xl flex items-center gap-2 transition-all shadow-lg teal-glow font-medium"
            >
              <Send className="w-5 h-5" />
              Submit Response
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}