export default function ChatModeSwitcher({ mode, onModeChange }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-xs text-subtle">Mode:</span>
      <div className="relative">
        {/* Single unified mode indicator - always "conversational" */}
        <div className="flex glass-panel p-1 rounded-xl">
          <button
            className="px-3 py-1.5 rounded-lg text-xs font-medium neo-pressed text-high-contrast flex items-center gap-1.5 cursor-default"
          >
            <span className="text-xs">💬</span>
            <span>Research Mode</span>
          </button>
        </div>
        
        {/* Description Tooltip */}
        <div className="absolute -bottom-8 left-1/2 transform -translate-x-1/2 opacity-0 group-hover:opacity-100 transition-opacity duration-200 pointer-events-none">
          <div className="glass-panel text-high-contrast text-xs rounded-lg px-3 py-2 whitespace-nowrap border border-white/10">
            Research & chat with browser tools + sequential thinking
          </div>
        </div>
      </div>
    </div>
  );
}