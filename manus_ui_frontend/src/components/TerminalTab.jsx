import { useEffect, useRef, useState, useCallback } from 'react';
import { Terminal } from 'xterm';
import { FitAddon } from 'xterm-addon-fit';
import { AttachAddon } from 'xterm-addon-attach';
import { SearchAddon } from 'xterm-addon-search';
import { WebLinksAddon } from 'xterm-addon-web-links';
import 'xterm/css/xterm.css';
import { Terminal as TerminalIcon, Search, Maximize2, Minimize2, Palette } from 'lucide-react';

const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
const wsHost = import.meta.env.VITE_BACKEND_HOST ?? window.location.hostname;
const wsPort = import.meta.env.VITE_BACKEND_PORT ?? '8002';
const TERMINAL_WS_URL = `${wsProtocol}//${wsHost}:${wsPort}/api/terminal-ws`;
const MAX_RECONNECT_ATTEMPTS = 3;
const RECONNECT_DELAYS = [1000, 2000, 4000];

export default function TerminalTab() {
  const terminalRef = useRef(null);
  const xtermRef = useRef(null);
  const socketRef = useRef(null);
  const searchAddonRef = useRef(null);
  const fitAddonRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const isMountedRef = useRef(true);

  const [status, setStatus] = useState('Initializing...');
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

  const cleanup = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    if (socketRef.current) {
      try {
        socketRef.current.close();
      } catch (e) {
        console.warn('Failed to close terminal socket gracefully', e);
      }
      socketRef.current = null;
    }
  }, []);

  const connectWebSocket = useCallback(() => {
    if (socketRef.current && (socketRef.current.readyState === WebSocket.CONNECTING || socketRef.current.readyState === WebSocket.OPEN)) {
      console.log('⏸️ Terminal socket already active, skipping connect');
      return;
    }

    if (reconnectAttempt >= MAX_RECONNECT_ATTEMPTS) {
      setStatus('Connection failed. Click to retry.');
      return;
    }

    setStatus(reconnectAttempt === 0 ? 'Connecting...' : `Reconnecting (${reconnectAttempt + 1}/${MAX_RECONNECT_ATTEMPTS})...`);

    const socket = new WebSocket(TERMINAL_WS_URL);
    socketRef.current = socket;

    socket.onopen = () => {
      if (!isMountedRef.current) {
        socket.close();
        return;
      }

      setStatus('Connected');
      setReconnectAttempt(0);
      const attachAddon = new AttachAddon(socket);
      xtermRef.current?.loadAddon(attachAddon);
    };

    socket.onclose = (event) => {
      if (!isMountedRef.current) return;

      console.warn('🚫 Terminal socket closed', event);
      socketRef.current = null;

      if (!event.wasClean && reconnectAttempt < MAX_RECONNECT_ATTEMPTS) {
        const delay = RECONNECT_DELAYS[Math.min(reconnectAttempt, RECONNECT_DELAYS.length - 1)];
        setStatus(`Disconnected. Reconnecting in ${delay / 1000}s...`);
        reconnectTimeoutRef.current = setTimeout(() => {
          if (isMountedRef.current) {
            setReconnectAttempt((prev) => prev + 1);
          }
        }, delay);
      } else {
        setStatus(event.wasClean ? 'Disconnected' : 'Connection failed. Click to retry.');
      }
    };

    socket.onerror = (error) => {
      if (!isMountedRef.current) return;
      console.error('❌ Terminal socket error', error);
      setStatus('Connection error');
    };
  }, [reconnectAttempt]);

  const handleManualReconnect = useCallback(() => {
    cleanup();
    setReconnectAttempt(0);
    setTimeout(() => connectWebSocket(), 100);
  }, [cleanup, connectWebSocket]);

  const disconnectWebSocket = useCallback(() => {
    cleanup();
    setStatus('Disconnected');
  }, [cleanup]);

  const toggleFullscreen = () => {
    const elem = terminalRef.current?.parentElement;
    if (!elem) return;

    if (!document.fullscreenElement) {
      elem.requestFullscreen().catch(console.error);
    } else {
      document.exitFullscreen().catch(console.error);
    }
  };

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));
  };

  useEffect(() => {
    isMountedRef.current = true;

    if (terminalRef.current && !xtermRef.current) {
      const term = new Terminal({
        theme: themes[theme],
        cursorBlink: true,
        fontSize: 13,
        fontFamily: 'Menlo, Monaco, "Courier New", monospace',
        lineHeight: 1.2,
        convertEol: true,
        scrollback: 1500,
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

      connectWebSocket();

      const resizeObserver = new ResizeObserver(() => {
        try {
          if (terminalRef.current?.offsetHeight) {
            fitAddon.fit();
          }
        } catch (error) {
          console.warn('Terminal resize error', error);
        }
      });
      const parentEl = terminalRef.current.parentElement;
      if (parentEl) {
        resizeObserver.observe(parentEl);
      }

      const handleFullscreenChange = () => setIsFullscreen(!!document.fullscreenElement);
      document.addEventListener('fullscreenchange', handleFullscreenChange);

      const handleKeyDown = (event) => {
        if (event.ctrlKey && event.key === 'f') {
          event.preventDefault();
          setShowSearch((prev) => !prev);
        }
      };
      document.addEventListener('keydown', handleKeyDown);

      return () => {
        resizeObserver.disconnect();
        document.removeEventListener('fullscreenchange', handleFullscreenChange);
        document.removeEventListener('keydown', handleKeyDown);
      };
    }

    return () => {
      isMountedRef.current = false;
      cleanup();
    };
  }, [cleanup, connectWebSocket, theme, themes]);

  useEffect(() => {
    if (xtermRef.current && !xtermRef.current._isDisposed) {
      try {
        xtermRef.current.options.theme = themes[theme];
      } catch (error) {
        console.warn('Failed to update terminal theme', error);
      }
    }
  }, [theme, themes]);

  useEffect(() => {
    if (searchAddonRef.current && searchQuery) {
      searchAddonRef.current.findNext(searchQuery);
    }
  }, [searchQuery]);

  useEffect(() => {
    if (reconnectAttempt > 0 && reconnectAttempt < MAX_RECONNECT_ATTEMPTS) {
      connectWebSocket();
    }
  }, [reconnectAttempt, connectWebSocket]);

  return (
    <div className="h-full flex flex-col bg-[#0a0f1e]">
      <div className="flex-none bg-slate-900/50 px-4 py-2 text-sm text-slate-300 border-b border-slate-700/50 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <TerminalIcon className="w-4 h-4 text-teal-400" />
          <span>Live Terminal - {status}</span>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setShowSearch((prev) => !prev)} title="Search (Ctrl+F)" className="hover:text-white">
            <Search className="w-4 h-4" />
          </button>
          <button onClick={toggleTheme} title="Toggle Theme" className="hover:text-white">
            <Palette className="w-4 h-4" />
          </button>
          <button onClick={toggleFullscreen} title="Fullscreen" className="hover:text-white">
            {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
          </button>
          {(status.includes('Failed') || status.includes('error')) && (
            <button onClick={handleManualReconnect} className="text-red-400 hover:text-red-300 px-2" title="Reconnect terminal">
              Reconnect
            </button>
          )}
        </div>
      </div>
      {showSearch && (
        <div className="flex-none p-2 bg-slate-800">
          <input
            type="text"
            value={searchQuery}
            onChange={(event) => setSearchQuery(event.target.value)}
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
