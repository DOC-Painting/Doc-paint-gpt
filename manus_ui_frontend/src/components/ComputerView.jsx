import { useState, useEffect } from 'react';
import { Code2, Terminal, Globe } from 'lucide-react';
import EditorTab from './EditorTab';
import TerminalTab from './TerminalTab';
import BrowserTab from './BrowserTab';
import OverlayControls from './OverlayControls';

export default function ComputerView({ file, vncUrl, agentView, conversationView }) {
  const [activeTab, setActiveTab] = useState('editor');

  useEffect(() => {
    if (conversationView) {
      setActiveTab(conversationView);
    } else if (agentView) {
      setActiveTab(agentView);
    }
  }, [agentView, conversationView]);

  const TabButton = ({ name, view, icon: Icon }) => (
    <button
      onClick={() => setActiveTab(view)}
      className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all flex items-center gap-1.5 ${
        activeTab === view
          ? 'neo-pressed text-high-contrast'
          : 'neo-raised text-subtle hover:text-high-contrast'
      }`}
    >
      <Icon className="w-3.5 h-3.5" />
      {name}
    </button>
  );

  return (
    <div className="h-full flex flex-col">
      <div className="flex items-center justify-between p-4 border-b border-white/10">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg neo-raised flex items-center justify-center">
            <Code2 className="w-4 h-4 text-high-contrast" />
          </div>
          <span className="text-sm font-semibold text-high-contrast">
            Manus's Computer
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          <TabButton name="Editor" view="editor" icon={Code2} />
          <TabButton name="Terminal" view="terminal" icon={Terminal} />
          <TabButton name="Browser" view="browser" icon={Globe} />
        </div>
      </div>
      
      <div className="flex-1 overflow-hidden">
        <div className={activeTab === 'editor' ? 'h-full' : 'hidden'}>
          <EditorTab file={file} />
        </div>
        <div className={activeTab === 'terminal' ? 'h-full' : 'hidden'}>
          <TerminalTab />
        </div>
        <div className={activeTab === 'browser' ? 'h-full flex flex-col' : 'hidden'}>
          <div className="flex-1">
            <BrowserTab url={vncUrl} />
          </div>
          {vncUrl && (
            <OverlayControls vncUrl={vncUrl} />
          )}
        </div>
      </div>
    </div>
  );
}
