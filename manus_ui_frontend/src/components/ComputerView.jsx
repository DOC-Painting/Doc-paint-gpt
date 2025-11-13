import { useState, useEffect } from 'react';
import { Code2, Terminal, Globe } from 'lucide-react';
import EditorTab from './EditorTab';
import TerminalTab from './TerminalTab';
import BrowserTab from './BrowserTab';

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
          ? 'bg-teal-600 text-white'
          : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
      }`}
    >
      <Icon className="w-3.5 h-3.5" />
      {name}
    </button>
  );

  return (
    <div className="h-full flex flex-col">
      <div className="flex items-center justify-between p-4 border-b border-slate-700/50">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500/20 to-purple-500/20 flex items-center justify-center">
            <Code2 className="w-4 h-4 text-slate-300" />
          </div>
          <span className="text-sm font-semibold text-slate-100">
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
          <EditorTab
            file={file}
            onChange={() => {}}
          />
        </div>
        <div className={activeTab === 'terminal' ? 'h-full' : 'hidden'}>
          <TerminalTab />
        </div>
        <div className={activeTab === 'browser' ? 'h-full' : 'hidden'}>
          <BrowserTab url={vncUrl} />
        </div>
      </div>
    </div>
  );
}
