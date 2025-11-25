import { useState, useEffect } from 'react';

export function useSimpleResearchChat(prompt, setMessages) {
  const [phase, setPhase] = useState('idle'); // 'idle', 'researching', 'done', 'error'
  const [currentView, setCurrentView] = useState('browser'); // Default to browser for research
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState(null);
  const [planSteps, setPlanSteps] = useState([]);
  const [currentFile, setCurrentFile] = useState(null);
  const [vncUrl, setVncUrl] = useState(null);
  const [approvalRequired, setApprovalRequired] = useState(null);
  const [approvedDocuments, setApprovedDocuments] = useState({});
  const [fileTree, setFileTree] = useState([]);
  const [evidenceTimeline, setEvidenceTimeline] = useState([]);
  const [researchWarnings, setResearchWarnings] = useState([]);
  const [browserEvents, setBrowserEvents] = useState([]);
  const [researchProgress, setResearchProgress] = useState([]);
  
  // NEW: Research spec state for structured synthesis
  const [researchSpec, setResearchSpec] = useState(null);      // Golden copy from API
  const [editedSpec, setEditedSpec] = useState(null);          // Editable draft for UI

  // Fetch VNC URL on mount
  useEffect(() => {
    const fetchVncUrl = async () => {
      try {
        const response = await fetch('http://localhost:8002/api/browser/vnc-url');
        const data = await response.json();
        if (data.vnc_url) {
          console.log('📺 VNC URL fetched:', data.vnc_url);
          setVncUrl(data.vnc_url);
        }
      } catch (error) {
        console.error('❌ Failed to fetch VNC URL:', error);
      }
    };
    
    fetchVncUrl();
  }, []); // Run once on mount

  useEffect(() => {
    if (!prompt) {
      console.log('⏸️ useSimpleResearchChat: No prompt, skipping');
      return;
    }

    console.log('🔄 useSimpleResearchChat: Starting with prompt:', prompt);

    // Reset state for new prompt
    setPhase('researching');
    setCurrentView('browser'); // Default to browser view for research
    setIsProcessing(true);
    setError(null);
    setPlanSteps([]);
    setBrowserEvents([]);
    setResearchWarnings([]);
    setEvidenceTimeline([]);
    setResearchSpec(null);      // NEW: Reset spec state
    setEditedSpec(null);        // NEW: Reset edited spec
    
    // Make API call to simple research chat
    const researchChat = async () => {
      try {
        console.log('📡 Making research request to simple research chat...');
        
        const response = await fetch('http://localhost:8002/api/simple-research-chat', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            message: prompt
          }),
        });

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        console.log('✅ Research response received:', data);

        // NEW: Capture structured_synthesis if present
        if (data.structured_synthesis) {
          console.log('📊 Structured synthesis received:', {
            hasSpec: !!data.structured_synthesis,
            evidenceCount: data.structured_synthesis?.metadata?.evidence_count,
            isSufficient: data.structured_synthesis?.metadata?.is_sufficient,
            hasBuildPlan: data.structured_synthesis?.build_plan?.length > 0
          });
          
          // Deep clone for editedSpec (simple JSON clone since it's pure data)
          const specCopy = JSON.parse(JSON.stringify(data.structured_synthesis));
          
          setResearchSpec(data.structured_synthesis);  // Golden copy
          setEditedSpec(specCopy);                     // Editable draft
        } else {
          console.log('ℹ️ No structured_synthesis in response (may be using coarse evidence)');
          setResearchSpec(null);
          setEditedSpec(null);
        }

        // Add research assistant response to messages
        setMessages(prev => [...prev, {
          agent: 'Research Assistant',
          content: data.response || 'Research completed',
          phase: 'done',
          tools_used: data.tools_used || [],
          timestamp: data.timestamp
        }]);

        setPhase('done');
        setIsProcessing(false);
        
        // Set appropriate view based on tools used
        if (data.tools_used && data.tools_used.includes('browser_use')) {
          setCurrentView('browser');
        }

      } catch (error) {
        console.error('❌ Research chat error:', error);
        setError(`Research failed: ${error.message}`);
        setPhase('error');
        setIsProcessing(false);
        
        // Add error message to chat
        setMessages(prev => [...prev, {
          agent: 'Research Assistant',
          content: `I encountered an error while researching: ${error.message}`,
          phase: 'error'
        }]);
      }
    };

    researchChat();
    
  }, [prompt, setMessages]);

  // Method to manually stop the research chat
  const stopResearch = () => {
    setPhase('idle');
    setIsProcessing(false);
    setError(null);
  };

  // Method to clear messages and start fresh
  const clearSession = () => {
    stopResearch();
    setMessages([]);
    console.log('🗑️ Simple research chat session cleared');
  };

  // Placeholder approval handlers for simple research mode
  const handleApprove = () => {
    console.log('Simple research mode: Approve not implemented');
  };

  const handleReject = () => {
    console.log('Simple research mode: Reject not implemented');
  };

  return {
    phase,
    currentView,
    isProcessing,
    error,
    planSteps,
    currentFile,
    vncUrl,
    approvalRequired,
    approvedDocuments,
    fileTree,
    evidenceTimeline,
    researchWarnings,
    browserEvents,
    researchProgress,
    handleApprove,
    handleReject,
    stopResearch,
    clearSession
  };
}