import { VncScreen } from 'react-vnc';
import { useRef, useState, useEffect } from 'react';
import { Globe, AlertCircle } from 'lucide-react';

export default function BrowserTab({ url }) {
  const ref = useRef();
  const [connectionState, setConnectionState] = useState('disconnected');
  const [error, setError] = useState(null);

  useEffect(() => {
    if (url) {
      console.log('🔌 BrowserTab: Attempting VNC connection to:', url);
      setConnectionState('connecting');
    }
  }, [url]);

  if (!url) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <Globe className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <div className="text-slate-400 mb-2">Waiting for browser sandbox...</div>
          <div className="text-xs text-slate-500">VNC connection will appear here</div>
        </div>
      </div>
    );
  }

  const handleConnect = () => {
    console.log('✅ VNC Connected successfully');
    setConnectionState('connected');
    setError(null);
  };

  const handleDisconnect = () => {
    console.log('🔌 VNC Disconnected');
    setConnectionState('disconnected');
  };

  const handleError = (err) => {
    console.error('❌ VNC Error:', err);
    setError(err?.message || 'Connection failed');
    setConnectionState('error');
  };

  if (connectionState === 'error') {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center max-w-md">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-3" />
          <div className="text-slate-300 mb-2">VNC Connection Failed</div>
          <div className="text-xs text-slate-500 mb-4">{error}</div>
          <div className="text-xs text-slate-600">
            URL: {url}
            <br />
            Check that websockify is running on port 6080
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col bg-slate-950">
      <div className="flex-none bg-slate-900/50 px-3 py-1.5 text-sm text-slate-300 border-b border-slate-700/50 flex items-center justify-between">
        <div className="flex items-center gap-1.5">
          <Globe className="w-3.5 h-3.5 text-teal-400" />
          <span>Live Browser</span>
        </div>
        <span className={`text-xs ${connectionState === 'connected' ? 'text-emerald-400' : 'text-yellow-400'}`}>
          ● {connectionState === 'connected' ? 'Connected' : 'Connecting...'}
        </span>
      </div>
      <div className="flex-1">
        <VncScreen
          url={url}
          scaleViewport
          background="#0a0f1e"
          style={{ width: '100%', height: '100%' }}
          ref={ref}
          onConnect={handleConnect}
          onDisconnect={handleDisconnect}
          onError={handleError}
        />
      </div>
    </div>
  );
}
