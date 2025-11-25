import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels';
import Sidebar from './components/Sidebar';
import ChatView from './components/ChatView';
import ComputerView from './components/ComputerView';
import ApprovalModal from './components/ApprovalModal';
import HumanInputModal from './components/HumanInputModal';
import ChatModeSwitcher from './components/ChatModeSwitcher';
import SpecFilesViewer from './components/SpecFilesViewer';
import InitialPromptModal from './components/InitialPromptModal';
import { useOpenManus } from './hooks/useOpenManus';

const backgroundOrbs = [
  {
    id: 'orb-1',
    className: 'absolute -top-32 -left-36 md:-top-28 md:-left-20',
    size: 'w-[30rem] h-[30rem] md:w-[36rem] md:h-[36rem]',
    gradient: 'from-teal-500/35 via-cyan-400/10 to-transparent'
  },
  {
    id: 'orb-2',
    className: 'absolute -bottom-32 -right-40 md:-bottom-44 md:-right-32',
    size: 'w-[34rem] h-[34rem] md:w-[42rem] md:h-[42rem]',
    gradient: 'from-sky-500/30 via-indigo-500/20 to-transparent'
  },
  {
    id: 'orb-3',
    className: 'absolute top-1/4 left-1/2 -translate-x-1/2',
    size: 'w-[24rem] h-[24rem] md:w-[28rem] md:h-[28rem]',
    gradient: 'from-emerald-500/25 via-cyan-500/10 to-transparent'
  }
];

const glassCardVariants = {
  hidden: { opacity: 0, y: 16 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4, ease: 'easeOut' } }
};

export default function App() {
  const [messages, setMessages] = useState([]);
  const [submittedPrompt, setSubmittedPrompt] = useState(null);
  const [showInitialModal, setShowInitialModal] = useState(false);
  const chatMode = 'conversational'; // Always use conversational mode
  const setChatMode = () => { }; // No-op - mode is fixed

  // Show initial modal on first load (only if no messages)
  useEffect(() => {
    if (messages.length === 0 && !submittedPrompt) {
      const timer = setTimeout(() => setShowInitialModal(true), 500);
      return () => clearTimeout(timer);
    }
  }, [messages.length, submittedPrompt]);

  // Use OpenManus hook as the single source of truth
  const activeHook = useOpenManus();

  const handleSendPrompt = (prompt) => {
    console.log('🚀 Submitting prompt:', prompt);

    // Close initial modal if open
    if (showInitialModal) {
      setShowInitialModal(false);
    }

    // Trigger research via useOpenManus hook (hook will add user message)
    console.log('🔬 Starting research via useOpenManus.startResearch()');
    activeHook.startResearch(prompt);
  };

  const handleNewTask = () => {
    setMessages([]);
    setSubmittedPrompt(null);
    activeHook.reset();
  };

  // Research spec handlers
  const [localEditedSpec, setLocalEditedSpec] = useState(null);

  const handleSpecChange = (newSpec) => {
    setLocalEditedSpec(newSpec);
  };

  const handleSpecReset = () => {
    if (activeHook.researchSpec) {
      // Reset to golden copy
      setLocalEditedSpec(JSON.parse(JSON.stringify(activeHook.researchSpec)));
    }
  };



  // Sync hook's editedSpec with local state when it changes
  useEffect(() => {
    if (activeHook.editedSpec && !localEditedSpec) {
      setLocalEditedSpec(activeHook.editedSpec);
    }
  }, [activeHook.editedSpec, localEditedSpec]);

  const isAgentWorking = activeHook.phase === 'design' || activeHook.phase === 'build' || activeHook.phase === 'researching' || activeHook.phase === 'processing';

  return (
    <div className="h-screen flex flex-col relative overflow-hidden bg-carbon-core text-pure-signal">
      {/* Simple carbon-core background with your custom colors */}
      <div className="absolute inset-0 bg-carbon-core" />

      {/* Top header bar - Neumorphic glass */}
      <motion.div
        className="relative z-10 h-16 neo-raised bg-gradient-to-br from-white/25 to-white/15 backdrop-blur-xl flex items-center justify-between px-8 mx-4 mt-4 rounded-3xl border border-white/30"
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0, transition: { duration: 0.4, ease: 'easeOut' } }}
      >
        <div className="flex items-center gap-4">
          <div className="w-10 h-10 rounded-xl neo-pressed flex items-center justify-center font-bold bg-gradient-to-br from-teal-500 to-cyan-600 text-white text-lg shadow-lg">
            M
          </div>
          <div>
            <h1 className="text-lg font-bold text-high-contrast">
              <span className="bg-gradient-to-r from-teal-400 to-cyan-400 bg-clip-text text-transparent">MANUS</span> AI
            </h1>
            <span className="text-[0.65rem] tracking-[0.3em] text-slate-500 uppercase">Intelligent Development</span>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <ChatModeSwitcher
            mode={chatMode}
            onModeChange={setChatMode}
          />
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl neo-pressed text-xs">
            <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse shadow-lg shadow-emerald-400/50"></div>
            <span className="text-emerald-400 font-medium">Connected</span>
          </div>
        </div>
      </motion.div>

      {/* Main content - Glass panels with gaps */}
      <motion.div
        className="flex-1 flex overflow-hidden relative z-10 p-4 gap-4"
        variants={glassCardVariants}
        initial="hidden"
        animate="visible"
      >
        <PanelGroup direction="horizontal">
          <Panel defaultSize={18} minSize={15} className="relative">
            <motion.div
              className="h-full neo-raised rounded-3xl overflow-hidden bg-gradient-to-br from-white/25 to-white/15 backdrop-blur-xl border border-white/30"
              variants={glassCardVariants}
              initial="hidden"
              animate="visible"
              transition={{ delay: 0.1 }}
            >
              <Sidebar
                onNewTask={handleNewTask}
                phase={activeHook.phase}
                planSteps={activeHook.planSteps}
                approvedDocuments={activeHook.approvedDocuments}
                fileTree={activeHook.fileTree}
                researchSpec={activeHook.researchSpec}
                editedSpec={activeHook.editedSpec}
                citationSnapshot={activeHook.citationSnapshot}
                onSubmitBuild={activeHook.submitBuildTask}
              />
            </motion.div>
          </Panel>

          <PanelResizeHandle className="w-2 hover:bg-white/20 transition-colors rounded-full mx-1" />

          <Panel defaultSize={82}>
            <PanelGroup direction="horizontal">
              <Panel defaultSize={50} minSize={30} className="relative">
                <motion.div
                  className={`h-full neo-raised rounded-3xl overflow-hidden bg-gradient-to-br from-white/25 to-white/15 backdrop-blur-xl border border-white/30 ${isAgentWorking ? 'shadow-[0_0_60px_rgba(6,182,212,0.9)]' : ''}`}
                  variants={glassCardVariants}
                  initial="hidden"
                  animate="visible"
                  transition={{ delay: 0.15 }}
                >
                  <div className="absolute top-6 left-7 text-xs font-semibold tracking-wider uppercase text-slate-500">Conversation</div>
                  <ChatView
                    messages={activeHook.messages}
                    planSteps={activeHook.planSteps}
                    phase={activeHook.phase}
                    onSendPrompt={handleSendPrompt}
                    browserEvents={activeHook.browserEvents}
                    researchProgress={activeHook.researchProgress}
                    evidenceTimeline={activeHook.evidenceTimeline}
                    researchWarnings={activeHook.researchWarnings}
                    citationSnapshot={activeHook.citationSnapshot}
                    sequentialThinkingSteps={activeHook.sequentialThinkingSteps}
                    isProcessing={activeHook.isProcessing}
                    error={activeHook.error}
                    currentView={activeHook.currentView}
                    humanInputRequest={activeHook.humanInputRequest}
                    onSubmitHumanInput={activeHook.submitHumanInput}
                  />
                </motion.div>
              </Panel>

              <PanelResizeHandle className="w-2 hover:bg-white/20 transition-colors rounded-full mx-1" />

              <Panel defaultSize={50} minSize={30} className="relative">
                <motion.div
                  className={`h-full neo-raised rounded-3xl overflow-hidden bg-gradient-to-br from-white/25 to-white/15 backdrop-blur-xl border border-white/30 ${activeHook.currentFile || activeHook.vncUrl || localEditedSpec ? 'shadow-[0_0_60px_rgba(6,182,212,0.9)]' : ''}`}
                  variants={glassCardVariants}
                  initial="hidden"
                  animate="visible"
                  transition={{ delay: 0.2 }}
                >
                  <div className="absolute top-6 right-7 text-xs font-semibold tracking-wider uppercase text-slate-500 text-right z-10">
                    {activeHook.phase === 'reviewing' ? 'Research Spec' : 'System View'}
                  </div>
                  {activeHook.phase === 'reviewing' && activeHook.researchSpec ? (
                    <SpecFilesViewer
                      specs={activeHook.researchSpec}
                      onSpecChange={(updatedSpecs) => {
                        // Update the editedSpec in the hook
                        // For now, we can just log it
                        console.log('Spec changed:', updatedSpecs);
                      }}
                      onApprove={(finalSpecs) => {
                        // Call the build submit handler from the hook
                        activeHook.submitBuildTask();
                      }}
                      isBuilding={isAgentWorking}
                    />
                  ) : (
                    <ComputerView
                      file={activeHook.currentFile}
                      vncUrl={activeHook.vncUrl}
                      agentView={activeHook.currentView}
                    />
                  )}
                </motion.div>
              </Panel>
            </PanelGroup>
          </Panel>
          <div className="absolute inset-y-4 left-1/2 -translate-x-1/2 pointer-events-none hidden xl:flex flex-col items-center gap-3">
            <div className="axis-marker">Research</div>
            <div className="w-px flex-1 axis-divider" />
            <div className="axis-marker">Synthesis</div>
          </div>
        </PanelGroup>
      </motion.div>

      {/* Approval Modal - handles both document approvals AND research spec */}
      <ApprovalModal
        approval={activeHook.approvalRequired}
        onApprove={activeHook.approvalRequired ? activeHook.handleApprove : activeHook.submitBuildTask}
        onReject={activeHook.handleReject}
        researchSpec={activeHook.approvalRequired ? null : activeHook.researchSpec}
        citationSnapshot={activeHook.citationSnapshot}
        filePaths={activeHook.filePaths}
        workspaceDir={activeHook.workspaceDir}
      />

      {/* Human Input Modal - handles requests for user input */}
      <HumanInputModal
        request={activeHook.humanInputRequest}
        onSubmit={activeHook.submitHumanInput}
      />

      {/* Initial Prompt Modal - shows on first load */}
      <InitialPromptModal
        isOpen={showInitialModal}
        onSubmit={handleSendPrompt}
        onClose={() => setShowInitialModal(false)}
      />
    </div>
  );
}
