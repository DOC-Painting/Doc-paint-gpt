import { useState, useEffect } from 'react';
import { AnimatePresence, motion } from 'framer-motion';

export default function OverlayControls({ vncUrl }) {
  const [isLegendVisible, setIsLegendVisible] = useState(true);
  const [overlayOpacity, setOverlayOpacity] = useState(0.7);
  const [boxOpacity, setBoxOpacity] = useState(0.3);
  const [hintCount, setHintCount] = useState(0);
  const [visibleHintCount, setVisibleHintCount] = useState(0);
  const [modalCount, setModalCount] = useState(0);
  const [isOverlayActive, setIsOverlayActive] = useState(false);
  const [expanded, setExpanded] = useState(true);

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

  const panelVariants = {
    open: { opacity: 1, height: 'auto' },
    collapsed: { opacity: 0, height: 0 }
  };

  return (
    <div className="neo-card-white glass-blur border border-white/10 px-4 py-3 space-y-3 text-xs text-slate-200">
      <button
        type="button"
        onClick={() => setExpanded(prev => !prev)}
        className="w-full flex items-center justify-between text-sm font-semibold text-slate-100"
      >
        <span className="flex items-center gap-2">
          <span className={`w-2 h-2 rounded-full ${isOverlayActive ? 'bg-emerald-400 animate-pulse shadow-[0_0_12px_rgba(16,185,129,0.6)]' : 'bg-slate-500'}`} />
          {isOverlayActive ? 'Overlay Legend — Active' : 'Overlay Legend — Inactive'}
          <span className="text-[10px] uppercase tracking-[0.3em] text-slate-400 ml-3">Hints {visibleHintCount}/{hintCount}</span>
          {modalCount > 0 && <span className="text-[10px] px-2 py-0.5 rounded-full bg-rose-500/20 text-rose-200 border border-rose-400/40">Modals: {modalCount}</span>}
        </span>
        <motion.span
          initial={false}
          animate={{ rotate: expanded ? 0 : -90 }}
          className="w-5 h-5 rounded-full bg-white/15 flex items-center justify-center text-white/80 shadow-[0_0_10px_rgba(255,255,255,0.35)]"
        >
          ▾
        </motion.span>
      </button>

      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div
            key="legend-panel"
            initial="collapsed"
            animate="open"
            exit="collapsed"
            variants={panelVariants}
            transition={{ duration: 0.28, ease: 'easeInOut' }}
            className="space-y-3 pt-2"
          >
            <div className="grid grid-cols-2 gap-2">
              <button
                onClick={toggleLegend}
                className={`px-3 py-2 rounded-lg text-xs font-medium transition ${
                  isLegendVisible 
                    ? 'bg-cyan-500/20 text-cyan-200 border border-cyan-500/30 shadow-[0_8px_16px_-8px_rgba(34,211,238,0.45)]' 
                    : 'bg-slate-800/60 text-slate-300 border border-slate-600/50 hover:bg-slate-700/70'
                }`}
                title="Toggle legend visibility (Alt+L)"
              >
                {isLegendVisible ? '👁️ Legend' : '🚫 Legend'}
              </button>

              <button
                onClick={refreshOverlay}
                className="px-3 py-2 rounded-lg text-xs font-medium bg-slate-800/60 text-slate-200 border border-slate-600/50 hover:bg-slate-700/70 transition"
                title="Refresh overlay hints"
              >
                🔄 Refresh
              </button>

              <button
                onClick={removeOverlay}
                className="px-3 py-2 rounded-lg text-xs font-medium bg-slate-800/60 text-slate-200 border border-slate-600/50 hover:bg-red-500/20 hover:border-red-500/30 hover:text-red-200 transition"
                title="Remove all overlay elements"
              >
                ❌ Remove
              </button>

              <button
                onClick={exportState}
                className="px-3 py-2 rounded-lg text-xs font-medium bg-slate-800/60 text-slate-200 border border-slate-600/50 hover:bg-slate-700/70 transition"
                title="Export overlay state as JSON"
              >
                💾 Export
              </button>
            </div>

            <div className="space-y-2 pt-2 border-t border-white/10">
              <div className="text-xs font-medium text-slate-200 uppercase tracking-[0.2em] text-white/70">Appearance</div>
              
              <div className="space-y-1">
                <div className="flex items-center justify-between text-xs text-slate-300">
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
                <div className="flex items-center justify-between text-xs text-slate-300">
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

            <div className="pt-2 border-t border-white/10 text-slate-400">
              <div className="space-y-1">
                <div>⌨️ <kbd className="px-1.5 py-0.5 bg-slate-800/70 rounded text-slate-200">Alt</kbd> + <kbd className="px-1.5 py-0.5 bg-slate-800/70 rounded text-slate-200">L</kbd> Toggle Legend</div>
                <div>🖱️ Hover elements for tooltips</div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}