import { useState, useEffect, useReducer, useRef } from 'react';

// --- Pure Helper Functions ---

const coerceContent = (value) => {
  if (value === null || value === undefined) return '';
  if (typeof value === 'string') return value;
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  if (Array.isArray(value)) {
    const joined = value.map(item => (typeof item === 'string' ? item : JSON.stringify(item, null, 2))).join('\n');
    return joined || '';
  }
  try {
    return JSON.stringify(value, null, 2);
  } catch (error) {
    return String(value);
  }
};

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

// --- Reducer State & Logic (Ported from useAgentConnection) ---

const initialState = {
  planSteps: [],
  currentFile: null,
  vncUrl: null,
  currentView: 'chat',
  phase: 'idle',
  approvalRequired: null,
  approvedDocuments: {},
  fileTree: [],
  evidenceTimeline: [],
  evidenceCount: 0,
  researchWarnings: [],
  browserEvents: [],
  researchProgress: [],
  sequentialThinkingSteps: [],
  // Research spec state for structured synthesis
  researchSpec: null,      // Golden copy from backend
  editedSpec: null,        // Editable draft for UI
  // Session management
  sessionId: null,
  connectionStatus: 'disconnected'
};

function conversationalReducer(state, action) {
  switch (action.type) {
    // === Connection & Phase Cases ===
    case 'vnc_ready':
      return {
        ...state,
        vncUrl: action.url || action.vnc_url || state.vncUrl,
        currentView: action.url || action.vnc_url ? 'browser' : state.currentView
      };
    case 'set_phase':
      return { ...state, phase: action.phase };
    case 'set_connection_status':
      return { ...state, connectionStatus: action.status };
    case 'set_session_id':
      return { ...state, sessionId: action.sessionId };
    case 'set_view':
      return { ...state, currentView: action.view };
    case 'done':
    case 'message_complete':
      return { ...state, phase: 'done' };
    case 'error':
      return { ...state, phase: 'error' };

    // === Plan Cases ===
    case 'plan': {
      const items = Array.isArray(action.content) ? action.content : [action.content].filter(Boolean);
      return {
        ...state,
        planSteps: items.map(text => ({
          text,
          status: 'pending',
          icon: getStepIcon(text)
        }))
      };
    }
    case 'plan_update':
      return {
        ...state,
        planSteps: state.planSteps.map((step, idx) =>
          idx === action.step_index
            ? { ...step, status: action.status }
            : step
        )
      };

    // === File & Editor Cases ===
    case 'file_update': {
      const size = action.content?.length || 0;
      const existing = state.fileTree.find(f => f.path === action.filename);
      const updatedFileTree = existing
        ? state.fileTree.map(file =>
            file.path === action.filename
              ? { ...file, size }
              : file
          )
        : [
            ...state.fileTree,
            {
              path: action.filename,
              name: action.filename.split('/').pop(),
              type: action.filename.split('.').pop(),
              size
            }
          ];

      return {
        ...state,
        currentFile: { filename: action.filename, content: action.content },
        currentView: 'editor',
        fileTree: updatedFileTree
      };
    }
    case 'file_append': {
      const incomingChunk = action.content_chunk || '';
      const previousContent = state.currentFile?.filename === action.filename ? state.currentFile.content || '' : '';
      const newContent = `${previousContent}${incomingChunk}`;
      const existing = state.fileTree.find(f => f.path === action.filename);
      const updatedFileTree = existing
        ? state.fileTree.map(file =>
            file.path === action.filename
              ? { ...file, size: (file.size || 0) + incomingChunk.length }
              : file
          )
        : [
            ...state.fileTree,
            {
              path: action.filename,
              name: action.filename.split('/').pop(),
              type: action.filename.split('.').pop(),
              size: incomingChunk.length
            }
          ];

      return {
        ...state,
        currentFile: { filename: action.filename, content: newContent },
        currentView: 'editor',
        fileTree: updatedFileTree
      };
    }

    // === Approval Cases ===
    case 'approval_required':
      return {
        ...state,
        phase: 'waiting_approval',
        approvalRequired: {
          stage: action.stage,
          document: action.document,
          content: action.content,
          message: action.message,
          approval_id: action.approval_id
        }
      };
    case 'document_approved':
      return {
        ...state,
        approvalRequired: null,
        approvedDocuments: {
          ...state.approvedDocuments,
          [action.stage]: action.payload
        }
      };
    case 'approval_cleared':
      return { ...state, approvalRequired: null };

    // === Research & Thinking Cases ===
    case 'sequential_thinking_step':
    case 'sequential_thinking': {
      const stepPayload = action.step || {};
      const content = action.content
        ?? stepPayload.thought
        ?? stepPayload.summary
        ?? stepPayload.content
        ?? '';

      const stepRecord = {
        thought_number: stepPayload.thought_number ?? action.thought_number ?? (state.sequentialThinkingSteps.length + 1),
        total_thoughts: stepPayload.total_thoughts ?? action.total_thoughts ?? action.total ?? null,
        content,
        session_id: stepPayload.session_id ?? action.session_id ?? null,
        next_thought_needed: stepPayload.next_thought_needed ?? action.next_thought_needed,
        timestamp: action.timestamp ?? stepPayload.timestamp ?? new Date().toISOString()
      };

      const existingIndex = state.sequentialThinkingSteps.findIndex(existing => {
        if (stepRecord.session_id && existing.session_id) {
          return existing.session_id === stepRecord.session_id && existing.thought_number === stepRecord.thought_number;
        }
        return existing.thought_number === stepRecord.thought_number;
      });

      let updatedSteps;
      if (existingIndex >= 0) {
        updatedSteps = [...state.sequentialThinkingSteps];
        updatedSteps[existingIndex] = { ...updatedSteps[existingIndex], ...stepRecord };
      } else {
        updatedSteps = [...state.sequentialThinkingSteps, stepRecord];
      }

      return {
        ...state,
        sequentialThinkingSteps: updatedSteps.sort((a, b) => (a.thought_number ?? 0) - (b.thought_number ?? 0))
      };
    }

    case 'research_warning':
      return {
        ...state,
        researchWarnings: [
          ...state.researchWarnings,
          {
            message: action.message,
            severity: action.severity || 'warning',
            timestamp: new Date().toISOString()
          }
        ]
      };

    case 'research_progress': {
      // DIAGNOSTIC: Log research progress event for debugging (from useAgentConnection)
      console.log('🔍 DIAGNOSTIC - Research progress event received:', action);
      
      let description;
      try {
        const rawDescription = action.description
          || action.message
          || (action.phase ? `${action.phase} progress` : 'Progress update');
          
        // Ensure description is a string, not an object
        if (typeof rawDescription === 'object') {
          description = JSON.stringify(rawDescription);
        } else {
          description = String(rawDescription);
        }
      } catch (e) {
        console.error('❌ Failed to process research progress description:', e);
        description = 'Research progress update';
      }

      const rawProgress = typeof action.progress === 'number'
        ? action.progress
        : typeof action.percent === 'number'
          ? action.percent
          : typeof action.progress === 'string'
            ? parseFloat(action.progress)
            : null;

      const progressValue = Number.isFinite(rawProgress) ? rawProgress : null;
      
      // Handle synthesis status specifically (from useAgentConnection)
      let step = action.step ?? action.phase ?? description;
      if (action.synthesis_status) {
        step = `Synthesis: ${action.synthesis_status}`;
      }

      return {
        ...state,
        researchProgress: [
          ...state.researchProgress,
          {
            step: step,
            phase: action.phase,
            progress: progressValue,
            description,
            timestamp: new Date().toISOString(),
            // Store raw data for debugging (from useAgentConnection)
            _rawData: {
              synthesis_status: action.synthesis_status,
              missing_requirements: action.missing_requirements,
              recommendations: action.recommendations
            }
          }
        ]
      };
    }

    // Research Spec Case (for structured synthesis)
    case 'structured_synthesis': {
      // Detailed logging (from useSimpleResearchChat)
      if (action.data) {
        console.log('📊 Structured synthesis received:', {
          hasSpec: !!action.data,
          evidenceCount: action.data?.metadata?.evidence_count,
          isSufficient: action.data?.metadata?.is_sufficient,
          hasBuildPlan: action.data?.build_plan?.length > 0
        });
      } else {
        console.log('ℹ️ No structured_synthesis in data (may be using coarse evidence)');
      }
      
      const specCopy = action.data ? JSON.parse(JSON.stringify(action.data)) : null;
      
      return {
        ...state,
        researchSpec: action.data,
        editedSpec: specCopy
      };
    }

    // Update edited spec (for HITL tweaks)
    case 'update_edited_spec':
      return {
        ...state,
        editedSpec: action.spec
      };

    // === Browser & Evidence Cases ===
    case 'tool_execution': {
      const event = {
        ...action,
        timestamp: new Date().toISOString()
      };
      return {
        ...state,
        currentView:
          action.tool === 'terminal'
            ? 'terminal'
            : action.tool === 'browser'
              ? 'browser'
              : state.currentView,
        browserEvents: [...state.browserEvents, event]
      };
    }
    case 'tool_result': {
      const event = {
        ...action,
        timestamp: new Date().toISOString()
      };
      return {
        ...state,
        browserEvents: [...state.browserEvents, event]
      };
    }
    case 'browser_action':
      return {
        ...state,
        currentView: 'browser',
        browserEvents: [
          ...state.browserEvents,
          { ...action, timestamp: new Date().toISOString() }
        ]
      };
    case 'evidence_collected':
      return {
        ...state,
        evidenceCount: state.evidenceCount + 1,
        evidenceTimeline: [
          ...state.evidenceTimeline,
          { ...action, timestamp: new Date().toISOString() }
        ]
      };

    // === Reset Case ===
    case 'reset':
      return {
        ...initialState,
        vncUrl: state.vncUrl,
        sessionId: state.sessionId,
        currentView: state.vncUrl ? 'browser' : 'chat'
      };

    default:
      return state;
  }
}

export function useConversationalChat(prompt, setMessages) {
  // Simple conversational chat hook - research handled separately
  
  // Phase 0: Use reducer for robust state management
  const [state, dispatch] = useReducer(conversationalReducer, initialState);
  const [eventSource, setEventSource] = useState(null);
  const [error, setError] = useState(null);
  const retryCount = useRef(0);
  const maxRetries = 3;

  const {
    planSteps,
    currentFile,
    vncUrl,
    currentView,
    phase,
    approvalRequired,
    approvedDocuments,
    fileTree,
    evidenceTimeline,
    evidenceCount,
    researchWarnings,
    browserEvents,
    researchProgress,
    sequentialThinkingSteps,
    researchSpec,
    editedSpec,
    sessionId,
    connectionStatus
  } = state;

  const isProcessing =
    phase === 'researching' ||
    phase === 'processing' ||
    phase === 'build';

  // Phase 1: Session management from localStorage (ported from useResearchChat)
  useEffect(() => {
    const savedSessionId = localStorage.getItem('conversationalChatSessionId');
    if (savedSessionId) {
      dispatch({ type: 'set_session_id', sessionId: savedSessionId });
      console.log('🔄 Restored session ID:', savedSessionId);
    } else {
      const newSessionId = `conv_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
      dispatch({ type: 'set_session_id', sessionId: newSessionId });
      localStorage.setItem('conversationalChatSessionId', newSessionId);
      console.log('🆕 Created new session ID:', newSessionId);
    }
  }, []);

  // Fetch VNC URL once so BrowserTab can connect
  useEffect(() => {
    const fetchVncUrl = async () => {
      try {
        const response = await fetch('http://localhost:8002/api/browser/vnc-url');
        const data = await response.json();
        if (data.vnc_url) {
          console.log('📺 VNC URL fetched:', data.vnc_url);
          dispatch({ type: 'vnc_ready', url: data.vnc_url });
        }
      } catch (err) {
        console.error('❌ Failed to fetch VNC URL:', err);
      }
    };

    fetchVncUrl();
  }, []);

  // Phase 1: Connection with retry logic (ported from useResearchChat)
  const createConnection = (url, isRetry = false) => {
    console.log('🔄 Creating connection:', url, isRetry ? '(retry)' : '');
    
    dispatch({ type: 'set_connection_status', status: 'connecting' });
    const evtSource = new EventSource(url);
    setEventSource(evtSource);

    evtSource.onopen = () => {
      console.log('✅ Connection opened');
      dispatch({ type: 'set_connection_status', status: 'connected' });
      retryCount.current = 0; // Reset retry count on successful connection
    };

    return evtSource;
  };

  const handleConnectionError = (url) => {
    console.error('❌ Connection error');
    dispatch({ type: 'set_connection_status', status: 'error' });
    
    // Implement retry logic with exponential backoff
    if (retryCount.current < maxRetries) {
      retryCount.current++;
      console.log(`🔄 Retrying connection (${retryCount.current}/${maxRetries})...`);
      
      setTimeout(() => {
        console.log('⏰ Retry timeout complete, creating new connection...');
        createConnection(url, true);
      }, 1000 * retryCount.current); // Exponential backoff: 1s, 2s, 3s
    } else {
      // Better error recovery (from useResearchChat)
      setError('Connection failed after multiple attempts');
      dispatch({ type: 'set_phase', phase: 'error' });
      dispatch({ type: 'error' });
      if (eventSource) {
        eventSource.close();
      }
    }
  };

  useEffect(() => {
    if (!prompt || !sessionId) {
      console.log('⏸️ useConversationalChat: No prompt or session, skipping');
      return;
    }

    console.log('🔄 useConversationalChat: Starting with prompt:', prompt, 'Session:', sessionId);

    // Reset state for new prompt
    dispatch({ type: 'reset' });
    dispatch({ type: 'set_phase', phase: 'processing' });
    setError(null);
    retryCount.current = 0;

    // Simple conversational endpoint
    const url = new URL('http://localhost:8002/api/chat/conversational');
    url.searchParams.append('message', prompt);
    url.searchParams.append('session_id', sessionId);
    
    console.log('📡 Creating connection to:', url.toString());

    const evtSource = createConnection(url.toString());
    console.log('✅ EventSource created');

    // Handle incoming messages - dispatch to reducer for state, setMessages for chat
    evtSource.onmessage = (event) => {
      const data = JSON.parse(event.data);
      console.log('📨 Event:', data.type);
      
      // Step 1: Pure state update via reducer
      dispatch(data);
      
      // Step 2: Side-effects (messages, connection control)
      switch (data.type) {
        case 'message_chunk':
          setMessages(prev => {
            const lastMessage = prev[prev.length - 1];
            if (lastMessage && lastMessage.agent === 'assistant' && !lastMessage.complete) {
              return [
                ...prev.slice(0, -1),
                {
                  ...lastMessage,
                  content: `${lastMessage.content || ''}${coerceContent(data.content)}`
                }
              ];
            }
            return [
              ...prev,
              {
                agent: 'assistant',
                content: coerceContent(data.content),
                phase: 'processing',
                complete: false
              }
            ];
          });
          break;

        case 'tool_execution':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `🔧 Using ${data.tool}: ${coerceContent(data.action || data.command || 'executing')}`,
            phase: phase
          }]);
          break;

        case 'tool_result':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `✅ Tool result: ${coerceContent(data.message || data.result)}`,
            phase: phase
          }]);
          break;

        case 'research_progress':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `📊 ${data.description || data.message || 'Progress'}${data.progress ? ` (${data.progress}%)` : ''}`,
            phase: 'researching'
          }]);
          break;

        case 'evidence_collected':
          if (typeof data.quality_score === 'number') {
            setMessages(prev => [...prev, {
              agent: 'System',
              content: `📚 Evidence: ${data.evidence_type} from ${data.domain} (Quality: ${(data.quality_score * 100).toFixed(1)}%)`,
              phase: 'researching'
            }]);
          }
          break;

        case 'research_warning':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `⚠️ ${data.message}`,
            phase: 'researching'
          }]);
          break;

        case 'sequential_thinking':
        case 'sequential_thinking_step':
          {
            const content = data.content
              ?? data.step?.thought
              ?? data.step?.summary
              ?? data.step?.content
              ?? '';

            // Dispatch to reducer to update sequentialThinkingSteps state
            dispatch({
              type: 'sequential_thinking',
              ...data
            });

            if (content) {
              setMessages(prev => {
                const last = prev[prev.length - 1];
                if (last && last.phase === 'sequential_thinking' && last.content === content) {
                  return prev;
                }
                return [
                  ...prev,
                  {
                    agent: 'Sequential Thinking',
                    content,
                    phase: 'sequential_thinking'
                  }
                ];
              });
            }
          }
          break;

        case 'structured_synthesis':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: '📊 Research spec generated - review and approve to build',
            phase: 'done'
          }]);
          // Smart view switching: if spec has browser data, show browser (from useSimpleResearchChat)
          if (data.data?.tools_used && data.data.tools_used.includes('browser_use')) {
            dispatch({ type: 'set_view', view: 'browser' });
          }
          break;

        case 'plan':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `📋 Build plan created with ${Array.isArray(data.content) ? data.content.length : 0} steps`,
            phase: 'build'
          }]);
          break;

        case 'file_update':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `📝 ${data.filename ? `Updated ${data.filename}` : 'File updated'}${data.content ? ` (${(data.content.length / 1024).toFixed(1)}KB)` : ''}`,
            phase: phase
          }]);
          break;

        case 'file_append':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `➕ ${data.filename ? `Appended to ${data.filename}` : 'File appended'}`,
            phase: phase
          }]);
          break;

        case 'message_complete':
          setMessages(prev => {
            const lastMessage = prev[prev.length - 1];
            if (lastMessage && lastMessage.agent === 'assistant') {
              return [
                ...prev.slice(0, -1),
                { ...lastMessage, complete: true, tools_used: data.tools_used || [] }
              ];
            }
            return prev;
          });
          dispatch({ type: 'set_connection_status', status: 'disconnected' });
          // Smart view switching based on tools used (from useSimpleResearchChat)
          if (data.tools_used && data.tools_used.includes('browser_use')) {
            dispatch({ type: 'set_view', view: 'browser' });
          }
          evtSource.close();
          break;

        case 'done':
          evtSource.close();
          dispatch({ type: 'set_connection_status', status: 'disconnected' });
          break;

        case 'error':
          setError(data.content);
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `❌ Error: ${coerceContent(data.content)}`,
            phase: 'error'
          }]);
          dispatch({ type: 'set_phase', phase: 'error' });
          evtSource.close();
          break;

        case 'warning':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `⚠️ ${data.message || coerceContent(data.content)}`,
            phase: 'info'
          }]);
          // Don't close connection or set error phase - just display warning
          break;

        default:
          console.log('ℹ️ Unhandled event type:', data.type);
          break;
      }
    };

    evtSource.onerror = () => {
      handleConnectionError(url.toString());
    };

    // Save the event source so we can close it
    setEventSource(evtSource);
    
    return () => {
      if (evtSource) {
        evtSource.close();
        setEventSource(null);
      }
    };
  }, [prompt, sessionId, setMessages]);

  // Phase 2: HITL - Update edited spec (for ResearchSpecPanel tweaks)
  const updateEditedSpec = (newSpec) => {
    console.log('✏️ Updating edited spec:', newSpec);
    dispatch({ type: 'update_edited_spec', spec: newSpec });
  };

  // Phase 3: Build - Submit the edited spec to backend and start build stream
  const submitBuildTask = async (spec) => {
    console.log('🚀 Submitting build task with spec:', spec);
    
    try {
      // POST the spec to /api/execute-specs endpoint
      const response = await fetch('http://localhost:8002/api/execute-specs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ spec, session_id: sessionId })
      });
      
      if (!response.ok) {
        throw new Error(`Build submission failed: ${response.status}`);
      }
      
      console.log('✅ Build task submitted, opening build stream...');
      dispatch({ type: 'set_phase', phase: 'build' });
      
      // TODO: Open SSE connection to /api/agent-stream for build progress
      
    } catch (error) {
      console.error('❌ Build submission failed:', error);
      setError(`Failed to submit build task: ${error.message}`);
      dispatch({ type: 'error' });
    }
  };

  // Approval handlers (for HITL workflow)
  const handleApprove = async () => {
    if (!approvalRequired) return;

    dispatch({
      type: 'document_approved',
      stage: approvalRequired.stage,
      payload: {
        filename: approvalRequired.document,
        content: currentFile?.content,
        approvedAt: new Date().toISOString()
      }
    });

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
  };

  const handleReject = async () => {
    if (!approvalRequired) return;

    const approvalId = approvalRequired.approval_id;

    dispatch({ type: 'approval_cleared' });
    dispatch({ type: 'set_phase', phase: 'idle' });

    try {
      await fetch('http://localhost:8002/api/agent/approve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          approval_id: approvalId,
          approved: false
        })
      });
    } catch (error) {
      console.error('Failed to send rejection:', error);
    }

    if (eventSource) {
      eventSource.close();
      setEventSource(null);
    }
  };

  // Session management utilities
  const clearSession = () => {
    if (eventSource) {
      eventSource.close();
      setEventSource(null);
    }
    const newSessionId = `conv_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    dispatch({ type: 'set_session_id', sessionId: newSessionId });
    localStorage.setItem('conversationalChatSessionId', newSessionId);
    dispatch({ type: 'reset' });
    setMessages([]);
    console.log('🗑️ Session cleared, new session:', newSessionId);
  };

  const reconnect = () => {
    if (eventSource) {
      eventSource.close();
    }
    dispatch({ type: 'set_connection_status', status: 'disconnected' });
    retryCount.current = 0;
    console.log('🔄 Reconnecting...');
  };

  // Manual stop method (from useResearchChat)
  const stopResearch = () => {
    if (eventSource) {
      eventSource.close();
      setEventSource(null);
    }
    dispatch({ type: 'set_phase', phase: 'idle' });
    dispatch({ type: 'set_connection_status', status: 'disconnected' });
    retryCount.current = 0;
    console.log('⏹️ Research stopped by user');
  };

  // Derived citation snapshot for Research Console
  const citationSnapshot = (() => {
    const totalEvidence = evidenceTimeline.length;
    const citedItems = evidenceTimeline.filter(item => item.citation_key);
    const highQuality = citedItems.filter(item =>
      typeof item.quality_score === 'number' && item.quality_score >= 0.7
    );
    const citationCount = citedItems.length;
    const coverageRatio = totalEvidence > 0 ? citationCount / totalEvidence : 0;

    return {
      totalEvidence,
      highQualityEvidence: highQuality.length,
      citationCount,
      coverageRatio
    };
  })();

  // Return full state from reducer + methods
  return {
    // Core state
    isProcessing,
    error,
    phase,
    currentView,
    connectionStatus,
    sessionId,
    
    // Plan & files
    planSteps,
    currentFile,
    fileTree,
    
    // Browser & VNC
    vncUrl,
    browserEvents,
    
    // Research & evidence
    evidenceTimeline,
    evidenceCount,
    researchProgress,
    researchWarnings,
    sequentialThinkingSteps,
    
    // Approval workflow
    approvalRequired,
    approvedDocuments,
    
    // Research spec (Phase 2: HITL)
    researchSpec,
    editedSpec,
    citationSnapshot,
    
    // Methods
    handleApprove,
    handleReject,
    updateEditedSpec,
    submitBuildTask,
    clearSession,
    reconnect,
    stopResearch  // NEW: Manual stop for long-running tasks
  };
}