import { useState } from 'react';
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels';
import Sidebar from './components/Sidebar';
import ChatView from './components/ChatView';
import ComputerView from './components/ComputerView';
import ApprovalModal from './components/ApprovalModal';
import { useAgentStream } from './hooks/useAgentStream';

export default function App() {
  const [messages, setMessages] = useState([]);
  const [submittedPrompt, setSubmittedPrompt] = useState(null);

  const { planSteps, currentFile, vncUrl, currentView, phase, approvalRequired, approvedDocuments, fileTree, handleApprove, handleReject } = 
    useAgentStream(submittedPrompt, setMessages);

  const handleSendPrompt = (prompt) => {
    console.log('🚀 Submitting prompt:', prompt);
    setMessages([{ agent: 'user', content: prompt }]);
    setSubmittedPrompt(prompt);
    console.log('✅ Prompt submitted, triggering useAgentStream');
  };

  const handleNewTask = () => {
    setMessages([]);
    setSubmittedPrompt(null);
  };

  const isAgentWorking = phase === 'design' || phase === 'build';

  return (
    <div className="h-screen flex flex-col relative overflow-hidden bg-[#0a0f1e]">
      {/* Subtle dark gradient */}
      <div className="absolute inset-0 bg-gradient-to-br from-slate-900/50 via-slate-950/50 to-slate-900/50"></div>
      
      {/* Top header bar */}
      <div className="relative z-10 h-14 glass border-b border-slate-700/50 flex items-center justify-between px-6">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center font-bold text-white shadow-lg teal-glow text-sm">
            M
          </div>
          <div>
            <h1 className="text-base font-semibold text-white">
              Manus AI
            </h1>
            <span className="text-xs text-slate-400">MetaGPT + OpenManus</span>
          </div>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></div>
          <span className="text-slate-300">Connected</span>
        </div>
      </div>
      
      {/* Main content */}
      <div className="flex-1 flex overflow-hidden relative z-10 p-3 gap-3">
        <PanelGroup direction="horizontal">
          <Panel defaultSize={18} minSize={15} className="relative">
            <div className="h-full glass rounded-2xl shadow-2xl overflow-hidden">
              <Sidebar 
                onNewTask={handleNewTask} 
                phase={phase}
                planSteps={planSteps}
                approvedDocuments={approvedDocuments}
                fileTree={fileTree}
              />
            </div>
          </Panel>
          
          <PanelResizeHandle className="w-2 hover:bg-teal-500/20 transition-colors rounded-full mx-1" />
          
          <Panel defaultSize={82}>
            <PanelGroup direction="horizontal">
              <Panel defaultSize={50} minSize={30} className="relative">
                <div className={`h-full glass rounded-2xl shadow-2xl overflow-hidden ${isAgentWorking ? 'panel-active' : ''}`}>
                  <ChatView
                    messages={messages}
                    planSteps={planSteps}
                    phase={phase}
                    onSendPrompt={handleSendPrompt}
                  />
                </div>
              </Panel>
              
              <PanelResizeHandle className="w-2 hover:bg-teal-500/20 transition-colors rounded-full mx-1" />
              
              <Panel defaultSize={50} minSize={30} className="relative">
                <div className={`h-full glass rounded-2xl shadow-2xl overflow-hidden ${currentFile || vncUrl ? 'panel-active' : ''}`}>
                  <ComputerView
                    file={currentFile}
                    vncUrl={vncUrl}
                    agentView={currentView}
                  />
                </div>
              </Panel>
            </PanelGroup>
          </Panel>
        </PanelGroup>
      </div>

      {/* Approval Modal */}
      <ApprovalModal 
        approval={approvalRequired}
        onApprove={handleApprove}
        onReject={handleReject}
      />
    </div>
  );
}
