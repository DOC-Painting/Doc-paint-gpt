import { useState, useEffect } from 'react';

export function useAgentStream(prompt, setMessages) {
  const [planSteps, setPlanSteps] = useState([]);
  const [currentFile, setCurrentFile] = useState(null);
  const [vncUrl, setVncUrl] = useState(null);
  // const [terminalOutput, setTerminalOutput] = useState(''); // <-- REMOVED
  const [currentView, setCurrentView] = useState('terminal'); // Default to terminal
  const [phase, setPhase] = useState('idle');
  const [approvalRequired, setApprovalRequired] = useState(null);
  const [eventSource, setEventSource] = useState(null); // To close on reject
  const [approvedDocuments, setApprovedDocuments] = useState({
    prd: null,
    architecture: null,
    ard: null,
    build: []
  });
  const [fileTree, setFileTree] = useState([]);
  const [evidenceTimeline, setEvidenceTimeline] = useState([]);
  const [evidenceCount, setEvidenceCount] = useState(0);
  
  // Icon mapping for action types
  const getStepIcon = (text) => {
    const lower = text.toLowerCase();
    if (lower.includes('brows')) return '🌐';
    if (lower.includes('click')) return '👆';
    if (lower.includes('typ')) return '⌨️';
    if (lower.includes('creat')) return '📝';
    if (lower.includes('run')) return '⚙️';
    if (lower.includes('test')) return '🧪';
    return '📋';
  };
  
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
      console.log('⏸️ useAgentStream: No prompt, skipping');
      return;
    }

    console.log('🔄 useAgentStream: Starting with prompt:', prompt);

    // Reset state for new prompt
    setPlanSteps([]);
    setCurrentFile(null);
    // DON'T reset vncUrl - VNC server is always running in sandbox
    // setTerminalOutput(''); // <-- REMOVED
    setCurrentView('terminal'); // Start on the terminal tab
    setPhase('design');
    setApprovalRequired(null);
    setFileTree([]);

    const url = `http://localhost:8002/api/agent-stream?prompt=${encodeURIComponent(prompt)}`;
    console.log('📡 Creating EventSource:', url);
    
    const evtSource = new EventSource(url);
    
    setEventSource(evtSource); // Save to state so we can close it
    console.log('✅ EventSource created');

    evtSource.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      switch (data.type) {
        case 'vnc_ready':
          setVncUrl(data.url);
          setCurrentView('browser');
          break;
          
        case 'design_start':
          setPhase('design');
          // setTerminalOutput(prev => prev + '=== MetaGPT Design Phase Started ===\n'); // <-- REMOVED
          break;
          
        case 'design_thought':
          setMessages(prev => [...prev, {
            agent: data.agent,
            content: data.content,
            phase: 'design'
          }]);
          // setTerminalOutput(prev => prev + `[${data.agent}] ${data.content}\n`); // <-- REMOVED
          break;
          
        case 'plan':
          setPlanSteps(data.content.map(text => ({
            text,
            status: 'pending',
            icon: getStepIcon(text)
          })));
          // setTerminalOutput(prev => prev + '\n=== Build Plan Created ===\n' + data.content.map((s, i) => `${i + 1}. ${s}`).join('\n') + '\n\n'); // <-- REMOVED
          break;
          
        case 'plan_update':
          setPlanSteps(prev => prev.map((step, idx) =>
            idx === data.step_index
              ? { ...step, status: data.status }
              : step
          ));
          break;
        
        case 'file_update': { // Handles full file content
          setCurrentFile({
            filename: data.filename,
            content: data.content
          });
          setCurrentView('editor'); // Auto-switch to editor

          const filePath = data.filename;
          const segments = filePath.split('/');
          const fileName = segments[segments.length - 1];
          const extParts = fileName.split('.');
          const extension = extParts.length > 1 ? extParts.pop().toLowerCase() : 'file';

          // Update file tree
          setFileTree(prev => {
            const exists = prev.find(f => f.path === filePath);
            if (!exists) {
              return [
                ...prev,
                {
                  path: filePath,
                  name: fileName,
                  type: extension,
                  size: data.content?.length || 0
                }
              ];
            }
            // If it already exists, update size/content length to reflect latest
            return prev.map(file =>
              file.path === filePath
                ? { ...file, size: data.content?.length || file.size }
                : file
            );
          });
          break;
        }
          break;
          
        case 'file_append': // Handles streaming chunks
          setCurrentFile(prev => ({
            ...prev,
            filename: data.filename,
            content: (prev?.filename === data.filename ? prev.content : "") + data.content_chunk
          }));
          setCurrentView('editor'); // Auto-switch to editor
          setFileTree(prev => {
            const filePath = data.filename;
            return prev.map(file =>
              file.path === filePath
                ? { ...file, size: (file.size || 0) + (data.content_chunk?.length || 0) }
                : file
            );
          });
          break;
          
        // 'terminal_write' is REMOVED. The WebSocket handles this.
          
        case 'browser_action':
          // Log browser actions to the CHAT, not the terminal
          setMessages(prev => [...prev, {
            agent: 'Browser',
            content: `${data.action} - ${data.url || data.content}`,
            phase: 'build'
          }]);
          setCurrentView('browser');
          break;
          
        case 'approval_required':
          setApprovalRequired({
            stage: data.stage,
            document: data.document,
            content: data.content,
            message: data.message,
            approval_id: data.approval_id
          });
          setPhase('waiting_approval');
          break;
          
        case 'stage_transition':
          setPhase('build');
          // setTerminalOutput(prev => prev + '\n=== OpenManus Build Phase Started ===\n'); // <-- REMOVED
          break;
          
        case 'done':
          setPhase('done');
          // setTerminalOutput(prev => prev + '\n✅ Task completed successfully!\n'); // <-- REMOVED
          evtSource.close();
          break;
        
        case 'error':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `Error: ${data.content}`,
            phase: 'error'
          }]);
          setPhase('error');
          evtSource.close();
          break;
          
        case 'evidence_collected':
          // Update evidence timeline for UI display
          setEvidenceTimeline(prev => [...prev, {
            evidence_type: data.evidence_type,
            citation_key: data.citation_key,
            domain: data.domain,
            quality_score: data.quality_score,
            timestamp: new Date().toISOString()
          }]);
          
          // Update evidence count
          setEvidenceCount(prev => prev + 1);
          
          // Also add to messages for chat visibility
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `📚 Evidence collected: ${data.evidence_type} from ${data.domain} (Quality: ${(data.quality_score * 100).toFixed(1)}%)`,
            phase: 'research'
          }]);
          break;
      }
    };
    
    evtSource.onerror = () => {
      setPhase('error');
      // setTerminalOutput(prev => prev + '\n❌ Connection error\n'); // <-- REMOVED
      evtSource.close();
    };
    
    // Save the event source so we can close it on reject
    setEventSource(evtSource);
    
    return () => {
      evtSource.close();
      setEventSource(null);
    };
  }, [prompt, setMessages]);
  
  const handleApprove = async () => {
    if (approvalRequired) {
      // Save the approved document
      setApprovedDocuments(prev => ({
        ...prev,
        [approvalRequired.stage]: {
          filename: approvalRequired.document,
          content: currentFile?.content,
          approvedAt: new Date().toISOString()
        }
      }));
      
      try {
        await fetch('http://localhost:8002/api/agent/approve', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            approval_id: approvalRequired.approval_id,
            approved: true
          })
        });
      } catch (error) {
        console.error('Failed to send approval:', error);
      }
    }
    
    setApprovalRequired(null);
    // Let the backend send the next event to update the phase
  };

  const handleReject = async () => {
    if (approvalRequired) {
      try {
        await fetch('http://localhost:8002/api/agent/approve', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            approval_id: approvalRequired.approval_id,
            approved: false
          })
        });
      } catch (error) {
        console.error('Failed to send rejection:', error);
      }
    }
    
    setApprovalRequired(null);
    setPhase('idle');
    if (eventSource) {
      eventSource.close(); // Correctly close the stream
      setEventSource(null);
    }
  };

  return {
    planSteps,
    currentFile,
    vncUrl,
    // terminalOutput, // <-- REMOVED
    currentView,
    phase,
    approvalRequired,
    approvedDocuments,
    fileTree,
    evidenceTimeline,
    evidenceCount,
    handleApprove,
    handleReject
  };
}

