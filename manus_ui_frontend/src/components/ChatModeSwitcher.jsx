export default function ChatModeSwitcher({ mode, onModeChange }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-xs text-slate-400">Chat Mode:</span>
      <div className="relative">
        {/* Toggle Background */}
        <div className="flex bg-slate-700/50 rounded-lg p-1 border border-slate-600/30">
          {/* Agent Workflow Button */}
          <button
            onClick={() => onModeChange('agent')}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all duration-200 ${
              mode === 'agent'
                ? 'bg-teal-600 text-white shadow-lg shadow-teal-600/25'
                : 'text-slate-300 hover:text-white hover:bg-slate-600/50'
            }`}
          >
            <div className="flex items-center gap-1.5">
              <span className="text-xs">🏗️</span>
              <span>Agent Workflow</span>
            </div>
          </button>
          
          {/* Research Chat Button */}
          <button
            onClick={() => onModeChange('research')}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all duration-200 ${
              mode === 'research'
                ? 'bg-teal-600 text-white shadow-lg shadow-teal-600/25'
                : 'text-slate-300 hover:text-white hover:bg-slate-600/50'
            }`}
          >
            <div className="flex items-center gap-1.5">
              <span className="text-xs">🔬</span>
              <span>Research Chat</span>
            </div>
          </button>

          {/* Simple Research Button */}
          <button
            onClick={() => onModeChange('simple-research')}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all duration-200 ${
              mode === 'simple-research'
                ? 'bg-teal-600 text-white shadow-lg shadow-teal-600/25'
                : 'text-slate-300 hover:text-white hover:bg-slate-600/50'
            }`}
          >
            <div className="flex items-center gap-1.5">
              <span className="text-xs">🌐</span>
              <span>Simple Research</span>
            </div>
          </button>
        </div>
        
        {/* Description Tooltip */}
        <div className="absolute -bottom-8 left-1/2 transform -translate-x-1/2 opacity-0 group-hover:opacity-100 transition-opacity duration-200 pointer-events-none">
          <div className="bg-slate-800 text-white text-xs rounded px-2 py-1 whitespace-nowrap border border-slate-600">
            {mode === 'agent'
              ? 'MetaGPT design/build workflows'
              : mode === 'simple-research'
              ? 'Simple browser-based research'
              : 'Advanced research with streaming tools'
            }
          </div>
        </div>
      </div>
    </div>
  );
}