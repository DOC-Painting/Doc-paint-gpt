import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Sparkles, Send, X } from 'lucide-react';

export default function InitialPromptModal({ isOpen, onSubmit, onClose }) {
  const [input, setInput] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim()) {
      onSubmit(input);
      setInput('');
    }
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/70 backdrop-blur-md z-50"
            onClick={onClose}
          />

          {/* Modal */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.9, y: 20 }}
            transition={{ type: 'spring', damping: 25, stiffness: 300 }}
            className="fixed inset-0 z-50 flex items-center justify-center p-4"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="w-full max-w-2xl">
              {/* Neumorphic Card */}
              <div className="relative neo-raised rounded-3xl p-8 bg-gradient-to-br from-white/25 to-white/15 backdrop-blur-xl border border-white/30">
                {/* Close Button */}
                <button
                  onClick={onClose}
                  className="absolute top-4 right-4 w-8 h-8 rounded-full neo-raised hover:neo-pressed flex items-center justify-center text-slate-400 hover:text-white transition-all"
                >
                  <X className="w-4 h-4" />
                </button>

                {/* Header */}
                <div className="text-center mb-8">
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ delay: 0.2, type: 'spring', stiffness: 200 }}
                    className="inline-flex w-16 h-16 rounded-2xl bg-gradient-to-br from-teal-500 to-cyan-600 items-center justify-center mb-4 shadow-xl"
                  >
                    <Sparkles className="w-8 h-8 text-white" />
                  </motion.div>
                  
                  <motion.h2
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.3 }}
                    className="text-3xl font-bold text-high-contrast mb-2"
                  >
                    What do you want to build?
                  </motion.h2>
                  
                  <motion.p
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.4 }}
                    className="text-subtle text-sm"
                  >
                    Describe your project and AI will research, plan, and build it for you
                  </motion.p>
                </div>

                {/* Input Form */}
                <motion.form
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.5 }}
                  onSubmit={handleSubmit}
                  className="relative"
                >
                  <div className="relative neo-pressed rounded-2xl overflow-hidden">
                    <textarea
                      value={input}
                      onChange={(e) => setInput(e.target.value)}
                      placeholder="e.g., Build an MCP server for file management..."
                      className="w-full px-6 py-4 pr-16 bg-transparent text-slate-100 placeholder-slate-500 focus:outline-none resize-none"
                      rows={3}
                      autoFocus
                    />
                    <button
                      type="submit"
                      disabled={!input.trim()}
                      className="absolute right-3 bottom-3 w-10 h-10 rounded-xl bg-gradient-to-r from-teal-600 to-cyan-600 hover:from-teal-500 hover:to-cyan-500 disabled:from-slate-700 disabled:to-slate-700 disabled:cursor-not-allowed text-white flex items-center justify-center transition-all shadow-lg teal-glow"
                    >
                      <Send className="w-5 h-5" />
                    </button>
                  </div>

                  {/* Examples */}
                  <div className="mt-6 space-y-2">
                    <p className="text-xs text-slate-500 uppercase tracking-wider font-semibold">
                      Try these:
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {[
                        'Build an MCP server',
                        'Create a task manager app',
                        'Design a landing page'
                      ].map((example, idx) => (
                        <button
                          key={idx}
                          type="button"
                          onClick={() => setInput(example)}
                          className="px-3 py-1.5 rounded-lg neo-raised hover:neo-pressed text-xs text-subtle hover:text-high-contrast transition-all"
                        >
                          {example}
                        </button>
                      ))}
                    </div>
                  </div>
                </motion.form>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
