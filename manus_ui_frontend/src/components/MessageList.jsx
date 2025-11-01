export default function MessageList({ messages }) {
  return (
    <div className="space-y-3">
      {messages.map((msg, idx) => (
        <div key={idx} className="flex flex-col gap-1">
          <div className="text-xs text-slate-400 font-medium">
            {msg.agent === 'user' ? 'You' : msg.agent}
            {msg.phase && <span className="ml-2 text-teal-400">({msg.phase})</span>}
          </div>
          <div className={`p-3.5 rounded-xl shadow-md text-sm ${
            msg.agent === 'user' 
              ? 'bg-gradient-to-r from-teal-600 to-cyan-600 text-white ml-auto max-w-[80%]' 
              : 'glass-dark border border-slate-700/50 text-slate-100 mr-auto max-w-[80%]'
          }`}>
            {msg.content}
          </div>
        </div>
      ))}
    </div>
  );
}
