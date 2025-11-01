import { VncScreen } from 'react-vnc';
import { useRef } from 'react';
import { Globe } from 'lucide-react';

export default function BrowserTab({ url }) {
  const ref = useRef();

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

  return (
    <div className="h-full flex flex-col bg-slate-950">
      <div className="flex-none bg-slate-900/50 px-4 py-2 text-sm text-slate-300 border-b border-slate-700/50 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Globe className="w-4 h-4 text-teal-400" />
          <span>Live Browser</span>
        </div>
        <span className="text-xs text-emerald-400">● Connected</span>
      </div>
      <div className="flex-1">
        <VncScreen
          url={url}
          scaleViewport
          background="#0a0f1e"
          style={{ width: '100%', height: '100%' }}
          ref={ref}
        />
      </div>
    </div>
  );
}
