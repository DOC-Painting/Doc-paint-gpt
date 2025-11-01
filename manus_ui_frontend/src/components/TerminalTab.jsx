import { useEffect, useRef, useState } from 'react';
import { Terminal } from 'xterm';
import { FitAddon } from 'xterm-addon-fit';
import { AttachAddon } from 'xterm-addon-attach';
import { SearchAddon } from 'xterm-addon-search';
import { WebLinksAddon } from 'xterm-addon-web-links';
import 'xterm/css/xterm.css';
import { Terminal as TerminalIcon, Search, Maximize2, Minimize2, Palette } from 'lucide-react';

const TERMINAL_WS_URL = 'ws://localhost:8000/api/terminal-ws';
const RECONNECT_INTERVALS = [1000, 2000, 5000, 10000];

export default function TerminalTab() {
  const terminalRef = useRef(null);
  const xtermRef = useRef(null);
  const socketRef = useRef(null);
  const searchAddonRef = useRef(null);
  const fitAddonRef = useRef(null);

  const [status, setStatus] = useState('Connecting...');
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [theme, setTheme] = useState('dark');
  const [showSearch, setShowSearch] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [reconnectAttempt, setReconnectAttempt] = useState(0);

  const themes = {
    dark: {
      background: '#0a0f1e',
      foreground: '#e2e8f0',
      cursor: '#14b8a6',
      black: '#1e293b',
      red: '#ef4444',
      green: '#10b981',
      yellow: '#f59e0b',
      blue: '#3b82f6',
      magenta: '#a855f7',
      cyan: '#14b8a6',
      white: '#f1f5f9',
    },
    light: {
      background: '#ffffff',
      foreground: '#000000',
      cursor: '#ff0000',
      black: '#000000',
      red: '#cd0000',
      green: '#00cd00',
      yellow: '#cdcd00',
      blue: '#0000ee',
      magenta: '#cd00cd',
      cyan: '#00cdcd',
      white: '#e5e5e5',
    },
  };

  const connectWebSocket = () => {
    if (socketRef.current) return;

    setStatus('Connecting...');
    const socket = new WebSocket(TERMINAL_WS_URL);
    socketRef.current = socket;

    socket.onopen = () => {
      setStatus('Connected');
      setReconnectAttempt(0);
      console.log('🔌 WebSocket connected');

      const attachAddon = new AttachAddon(socket);
      xtermRef.current.loadAddon(attachAddon);
    };

    socket.onclose = (e) => {
      setStatus(`Disconnected. Reconnecting...`);
      console.warn('🚫 WebSocket closed:', e);
      socketRef.current = null;
      scheduleReconnect();
    };

    socket.onerror = (e) => {
      setStatus('Error. Reconnecting...');
      console.error('❌ WebSocket error:', e);
    };
  };

  const disconnectWebSocket = () => {
    if (socketRef.current) {
      socketRef.current.close();
      socketRef.current = null;
    }
  };

  const scheduleReconnect = () => {
    // Don't reconnect if we already have an active socket
    if (socketRef.current && socketRef.current.readyState !== WebSocket.CLOSED) {
      console.log('⏸️ Socket still active, skipping reconnect');
      return;
    }
    
    if (reconnectAttempt < RECONNECT_INTERVALS.length) {
      const delay = RECONNECT_INTERVALS[reconnectAttempt];
      console.log(`⏳ Scheduling reconnect attempt ${reconnectAttempt + 1} in ${delay}ms`);
      setTimeout(() => {
        setReconnectAttempt(reconnectAttempt + 1);
        connectWebSocket();
      }, delay);
    } else {
      setStatus('Failed to reconnect. Click to retry.');
    }
  };

  const toggleFullscreen = () => {
    const elem = terminalRef.current?.parentElement;
    if (elem) {
      if (!document.fullscreenElement) {
        elem.requestFullscreen().catch(console.error);
      } else {
        document.exitFullscreen();
      }
    }
  };

  const toggleTheme = () => {
    setTheme(theme === 'dark' ? 'light' : 'dark');
  };

  useEffect(() => {
    if (terminalRef.current && !xtermRef.current) {
      console.log('✅ Creating terminal instance...');

      const term = new Terminal({
        theme: themes[theme],
        cursorBlink: true,
        fontSize: 13,
        fontFamily: 'Menlo, Monaco, "Courier New", monospace',
        lineHeight: 1.2,
        convertEol: true,
      });
      xtermRef.current = term;

      const fitAddon = new FitAddon();
      fitAddonRef.current = fitAddon;
      term.loadAddon(fitAddon);

      term.loadAddon(new WebLinksAddon());

      const searchAddon = new SearchAddon();
      term.loadAddon(searchAddon);
      searchAddonRef.current = searchAddon;

      term.open(terminalRef.current);
      fitAddon.fit();
      term.focus();

      connectWebSocket()

      const resizeObserver = new ResizeObserver(() => {
        try {
          if (terminalRef.current && terminalRef.current.offsetHeight > 0) {
            fitAddon.fit();
          }
        } catch (e) {
          console.warn('Terminal resize error:', e);
        }
      });
      resizeObserver.observe(terminalRef.current.parentElement);

      const handleFullscreenChange = () => setIsFullscreen(!!document.fullscreenElement);
      document.addEventListener('fullscreenchange', handleFullscreenChange);

      const handleKeyDown = (e) => {
        if (e.ctrlKey && e.key === 'f') {
          e.preventDefault();
          setShowSearch(!showSearch);
        }
      };
      document.addEventListener('keydown', handleKeyDown);

      return () => {
        console.log('🧹 Cleanup triggered - React Strict Mode');
        // Don't clean up during React Strict Mode double-render
        // The terminal and WebSocket should stay alive
      };
    }
  }, []);

  useEffect(() => {
    if (xtermRef.current && !xtermRef.current._isDisposed) {
      try {
        xtermRef.current.options.theme = themes[theme];
      } catch (e) {
        console.warn('Failed to update theme:', e);
      }
    }
  }, [theme, themes]);

  useEffect(() => {
    if (searchAddonRef.current && searchQuery) {
      searchAddonRef.current.findNext(searchQuery);
    }
  }, [searchQuery]);

  return (
    <div className="h-full flex flex-col bg-[#0a0f1e]">
      <div className="flex-none bg-slate-900/50 px-4 py-2 text-sm text-slate-300 border-b border-slate-700/50 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <TerminalIcon className="w-4 h-4 text-teal-400" />
          <span>Live Terminal - {status}</span>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setShowSearch(!showSearch)} title="Search (Ctrl+F)" className="hover:text-white">
            <Search className="w-4 h-4" />
          </button>
          <button onClick={toggleTheme} title="Toggle Theme" className="hover:text-white">
            <Palette className="w-4 h-4" />
          </button>
          <button onClick={toggleFullscreen} title="Fullscreen" className="hover:text-white">
            {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
          </button>
          {status.includes('Failed') && (
            <button onClick={connectWebSocket} className="text-red-400 hover:text-red-300 px-2">Reconnect</button>
          )}
        </div>
      </div>
      {showSearch && (
        <div className="flex-none p-2 bg-slate-800">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search terminal..."
            className="w-full p-1 bg-slate-700 text-white rounded"
            autoFocus
          />
        </div>
      )}
      <div ref={terminalRef} className="flex-1 p-2 w-full h-full overflow-hidden" />
    </div>
  );
}
