import { useEffect, useReducer, useState } from 'react';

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
  } catch (err) {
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

// --- Reducer State & Logic ---

const initialState = {
  planSteps: [],
  currentFile: null,
  vncUrl: null,
  currentView: 'terminal',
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
  // NEW: Research spec state for structured synthesis
  researchSpec: null,      // Golden copy from backend
  editedSpec: null         // Editable draft for UI
};

function agentReducer(state, action) {
  switch (action.type) {
    // === Connection & Phase Cases ===
    case 'vnc_ready':
      return {
        ...state,
        vncUrl: action.url || action.vnc_url || state.vncUrl,
        currentView: action.url || action.vnc_url ? 'browser' : state.currentView
      };
    case 'design_start':
      return { ...state, phase: 'design' };
    case 'stage_transition':
      return { ...state, phase: 'build' };
    case 'set_phase':
      return { ...state, phase: action.phase };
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
        sequentialThinkingSteps: updatedSteps.sort((a, b) => (a.thought_number ?? 0) - (b.thought_number ?? 0)),
        browserEvents: [
          ...state.browserEvents,
          {
            type: 'sequential_thinking',
            thought_number: stepRecord.thought_number,
            total_thoughts: stepRecord.total_thoughts,
            content: stepRecord.content,
            session_id: stepRecord.session_id,
            next_thought_needed: stepRecord.next_thought_needed,
            timestamp: stepRecord.timestamp
          }
        ]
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
      // DIAGNOSTIC: Log research progress event for debugging
      console.log('🔍 DIAGNOSTIC - Research progress event received:', action);
      
      // Handle object serialization issues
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
      
      // Handle synthesis status specifically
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
            // Store raw data for debugging
            _rawData: {
              synthesis_status: action.synthesis_status,
              missing_requirements: action.missing_requirements,
              recommendations: action.recommendations
            }
          }
        ]
      };
    }

    // NEW: Structured synthesis case
    case 'structured_synthesis': {
      console.log('📊 Structured synthesis received:', action.data);
      
      // Deep clone the spec for editing (simple JSON clone since it's pure data)
      const specCopy = action.data ? JSON.parse(JSON.stringify(action.data)) : null;
      
      return {
        ...state,
        researchSpec: action.data,    // Golden copy
        editedSpec: specCopy           // Editable draft
      };
    }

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
        currentView: state.vncUrl ? 'browser' : 'terminal'
      };

    default:
      return state;
  }
}

export function useAgentConnection(agentTask, setMessages) {
  const [state, dispatch] = useReducer(agentReducer, initialState);
  const [eventSource, setEventSource] = useState(null);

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
    editedSpec
  } = state;

  const isProcessing =
    phase === 'design' ||
    phase === 'build' ||
    phase === 'researching' ||
    phase === 'processing';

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

  // Fetch VNC URL once
  useEffect(() => {
    const fetchVncUrl = async () => {
      try {
        const response = await fetch('http://localhost:8002/api/browser/vnc-url');
        const data = await response.json();
        if (data.vnc_url) {
          console.log('📺 VNC URL fetched:', data.vnc_url);
          dispatch({ type: 'vnc_ready', url: data.vnc_url });
        }
      } catch (error) {
        console.error('❌ Failed to fetch VNC URL:', error);
      }
    };

    fetchVncUrl();
  }, []);

  // Main connection effect
  useEffect(() => {
    if (!agentTask) {
      console.log('⏸️ useAgentConnection: No task, skipping');
      dispatch({ type: 'set_phase', phase: 'idle' });
      return undefined;
    }

    console.log(`🔄 useAgentConnection: Starting task: ${agentTask.type}`);

    dispatch({ type: 'reset' });

    const { type, prompt, sessionId } = agentTask;
    let url;

    if (type === 'build') {
      dispatch({ type: 'design_start' });
      url = `http://localhost:8002/api/agent-stream?prompt=${encodeURIComponent(prompt)}`;
      console.log('📡 Creating EventSource (Build):', url);
    } else if (type === 'research') {
      dispatch({ type: 'set_phase', phase: 'researching' });
      url = `http://localhost:8002/api/chat/research?message=${encodeURIComponent(prompt)}&session_id=${sessionId}`;
      console.log('📡 Creating EventSource (Research):', url);
    } else {
      console.error('❌ Unknown agent task type:', type);
      dispatch({ type: 'error' });
      return undefined;
    }

    const evtSource = new EventSource(url);
    setEventSource(evtSource);

    evtSource.onmessage = (event) => {
      const data = JSON.parse(event.data);

      // Step 1: pure state update via reducer
      dispatch(data);

      // Step 2: side-effects (messages, connection control)
      switch (data.type) {
        case 'design_thought':
          setMessages(prev => [...prev, {
            agent: data.agent,
            content: data.content,
            phase: data.phase || 'design'
          }]);
          break;
        case 'sequential_thinking_step':
        case 'sequential_thinking': {
          const content = data.content
            ?? data.step?.thought
            ?? data.step?.summary
            ?? data.step?.content
            ?? '';

          if (content) {
            setMessages(prev => {
              const last = prev[prev.length - 1];
              if (last && last.phase === 'sequential_thinking' && last.content === content) {
                return prev;
              }
              return [
                ...prev,
                {
                  agent: data.agent || 'Sequential Thinking',
                  content,
                  phase: 'sequential_thinking'
                }
              ];
            });
          }
          break;
        }
        case 'message_chunk':
          setMessages(prev => {
            const lastMessage = prev[prev.length - 1];
            if (lastMessage && lastMessage.agent === 'Research Assistant' && !lastMessage.complete) {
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
                agent: 'Research Assistant',
                content: coerceContent(data.content),
                phase: 'researching',
                complete: false
              }
            ];
          });
          break;
        case 'message_complete':
          setMessages(prev => {
            const lastMessage = prev[prev.length - 1];
            if (lastMessage && lastMessage.agent === 'Research Assistant') {
              return [
                ...prev.slice(0, -1),
                { ...lastMessage, complete: true }
              ];
            }
            return prev;
          });
          evtSource.close();
          break;
        case 'tool_execution':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `🔧 Using ${data.tool}: ${coerceContent(data.action || data.command || 'executing')}`,
            phase: 'researching'
          }]);
          break;
        case 'tool_result':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `✅ Tool result: ${coerceContent(data.message)} - ${data.status}`,
            phase: 'researching'
          }]);
          break;
        case 'browser_action':
          setMessages(prev => [...prev, {
            agent: 'Browser',
            content: `${data.action} - ${data.url || data.content}`,
            phase: agentTask.type === 'build' ? 'build' : 'researching'
          }]);
          break;
        case 'evidence_collected':
          if (typeof data.quality_score === 'number') {
            setMessages(prev => [...prev, {
              agent: 'System',
              content: `📚 Evidence collected: ${data.evidence_type} from ${data.domain} (Quality: ${(data.quality_score * 100).toFixed(1)}%)`,
              phase: 'research'
            }]);
          }
          break;
        case 'done':
          evtSource.close();
          break;
        case 'error':
          setMessages(prev => [...prev, {
            agent: 'System',
            content: `Error: ${coerceContent(data.content)}`,
            phase: 'error'
          }]);
          evtSource.close();
          break;
        default:
          break;
      }
    };

    evtSource.onerror = () => {
      dispatch({ type: 'error' });
      setMessages(prev => [...prev, {
        agent: 'System',
        content: 'Error: Connection to agent stream failed',
        phase: 'error'
      }]);
      evtSource.close();
    };

    return () => {
      evtSource.close();
      setEventSource(null);
    };
  }, [agentTask, setMessages]);

  // --- Approval Handlers ---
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

  return {
    planSteps,
    currentFile,
    vncUrl,
    currentView,
    phase,
    isProcessing,
    approvalRequired,
    approvedDocuments,
    fileTree,
    evidenceTimeline,
    evidenceCount,
    researchWarnings,
    browserEvents,
    researchProgress,
    sequentialThinkingSteps,
    citationSnapshot,
    researchSpec,
    editedSpec,
    handleApprove,
    handleReject
  };
}