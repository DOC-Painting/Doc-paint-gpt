import { useState, useEffect } from 'react';

export default function OverlayControls({ vncUrl }) {
  const [isLegendVisible, setIsLegendVisible] = useState(true);
  const [overlayOpacity, setOverlayOpacity] = useState(0.7);
  const [boxOpacity, setBoxOpacity] = useState(0.3);
  const [hintCount, setHintCount] = useState(0);
  const [visibleHintCount, setVisibleHintCount] = useState(0);
  const [modalCount, setModalCount] = useState(0);
  const [isOverlayActive, setIsOverlayActive] = useState(false);

  // Listen for overlay state updates from the VNC/browser
  useEffect(() => {
    const updateOverlayStatus = () => {
      // Check if enhanced overlay is available
      const hasEnhancedOverlay = typeof window !== 'undefined' && 
        window.__manusRangoEnhanced !== undefined;
      
      setIsOverlayActive(hasEnhancedOverlay);

      if (hasEnhancedOverlay) {
        try {
          // Get current state
          const state = window.__manusRangoEnhanced.exportEnhancedState();
          setHintCount(state.hints?.length || 0);
          setVisibleHintCount(state.hints?.filter(h => h.visible).length || 0);
          setModalCount(state.modals?.length || 0);
          setIsLegendVisible(state.legendState?.visible !== false);
        } catch (e) {
          console.debug('Could not get enhanced overlay state:', e);
        }
      }
    };

    // Update status periodically
    const interval = setInterval(updateOverlayStatus, 1000);
    
    // Initial check
    setTimeout(updateOverlayStatus, 500);

    return () => clearInterval(interval);
  }, [vncUrl]);

  const toggleLegend = () => {
    if (window.__manusRangoEnhanced) {
      window.__manusRangoEnhanced.toggleLegend();
      setIsLegendVisible(!isLegendVisible);
    }
  };

  const refreshOverlay = () => {
    if (window.__manusRangoEnhanced) {
      window.__manusRangoEnhanced.assignHints();
    }
  };

  const removeOverlay = () => {
    if (window.__manusRangoEnhanced) {
      window.__manusRangoEnhanced.removeHints();
      setHintCount(0);
      setVisibleHintCount(0);
      setModalCount(0);
    }
  };

  const configureStyles = () => {
    if (window.__manusRangoEnhanced) {
      window.__manusRangoEnhanced.configureStyles({
        legend: { opacity: overlayOpacity },
        boundingBox: { opacity: boxOpacity }
      });
    }
  };

  const exportState = () => {
    if (window.__manusRangoEnhanced) {
      const state = window.__manusRangoEnhanced.exportEnhancedState();
      console.log('Enhanced Overlay State:', state);
      
      // Download as JSON file
      const blob = new Blob([JSON.stringify(state, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `overlay-state-${Date.now()}.json`;
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  return (
    <div className="bg-slate-800/50 border-t border-slate-700/50 p-3 space-y-3">
      {/* Status Bar */}
      <div className="flex items-center justify-between text-xs">
        <div className="flex items-center gap-2">
          <div className={`w-2 h-2 rounded-full ${isOverlayActive ? 'bg-emerald-400 animate-pulse' : 'bg-slate-500'}`} />
          <span className={isOverlayActive ? 'text-emerald-300' : 'text-slate-400'}>
            {isOverlayActive ? 'Enhanced Overlay Active' : 'Overlay Inactive'}
          </span>
        </div>
        <div className="flex items-center gap-3 text-slate-400">
          <span>Hints: {visibleHintCount}/{hintCount}</span>
          {modalCount > 0 && <span>Modals: {modalCount}</span>}
        </div>
      </div>

      {/* Main Controls */}
      <div className="grid grid-cols-2 gap-2">
        <button
          onClick={toggleLegend}
          className={`px-3 py-2 rounded-lg text-xs font-medium transition ${
            isLegendVisible 
              ? 'bg-cyan-500/20 text-cyan-200 border border-cyan-500/30' 
              : 'bg-slate-700/50 text-slate-300 border border-slate-600/50 hover:bg-slate-700/70'
          }`}
          title="Toggle legend visibility (Alt+L)"
        >
          {isLegendVisible ? '👁️ Legend' : '🚫 Legend'}
        </button>

        <button
          onClick={refreshOverlay}
          className="px-3 py-2 rounded-lg text-xs font-medium bg-slate-700/50 text-slate-300 border border-slate-600/50 hover:bg-slate-700/70 transition"
          title="Refresh overlay hints"
        >
          🔄 Refresh
        </button>

        <button
          onClick={removeOverlay}
          className="px-3 py-2 rounded-lg text-xs font-medium bg-slate-700/50 text-slate-300 border border-slate-600/50 hover:bg-red-500/20 hover:border-red-500/30 hover:text-red-200 transition"
          title="Remove all overlay elements"
        >
          ❌ Remove
        </button>

        <button
          onClick={exportState}
          className="px-3 py-2 rounded-lg text-xs font-medium bg-slate-700/50 text-slate-300 border border-slate-600/50 hover:bg-slate-700/70 transition"
          title="Export overlay state as JSON"
        >
          💾 Export
        </button>
      </div>

      {/* Style Configuration */}
      <div className="space-y-2 pt-2 border-t border-slate-700/30">
        <div className="text-xs font-medium text-slate-300">Appearance</div>
        
        <div className="space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Legend Opacity</span>
            <span>{Math.round(overlayOpacity * 100)}%</span>
          </div>
          <input
            type="range"
            min="0.3"
            max="1"
            step="0.1"
            value={overlayOpacity}
            onChange={(e) => {
              setOverlayOpacity(parseFloat(e.target.value));
              configureStyles();
            }}
            className="w-full h-1 bg-slate-700 rounded-lg appearance-none cursor-pointer"
          />
        </div>

        <div className="space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Box Opacity</span>
            <span>{Math.round(boxOpacity * 100)}%</span>
          </div>
          <input
            type="range"
            min="0.1"
            max="0.8"
            step="0.1"
            value={boxOpacity}
            onChange={(e) => {
              setBoxOpacity(parseFloat(e.target.value));
              configureStyles();
            }}
            className="w-full h-1 bg-slate-700 rounded-lg appearance-none cursor-pointer"
          />
        </div>
      </div>

      {/* Keyboard Shortcuts */}
      <div className="pt-2 border-t border-slate-700/30">
        <div className="text-xs text-slate-500 space-y-1">
          <div>⌨️ <kbd className="px-1 py-0.5 bg-slate-700 rounded text-slate-300">Alt</kbd> + <kbd className="px-1 py-0.5 bg-slate-700 rounded text-slate-300">L</kbd> Toggle Legend</div>
          <div>🖱️ Hover elements for tooltips</div>
        </div>
      </div>
    </div>
  );
}