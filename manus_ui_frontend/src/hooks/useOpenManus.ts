/**
 * useOpenManus - The "One Hook" for Complete OpenManus Integration
 * * This hook replaces all fragmented hooks (useConversationalChat, useAgentConnection, etc.)
 * with a single state machine that tracks the entire lifecycle:
 * * Flow: idle → researching → reviewing → building → completed
 * * Manages:
 * - SSE streams for research and build phases
 * - WebSocket for bidirectional terminal communication
 * - All state transitions and event handling
 * - Session threading across Loop1 → Loop2
 */

import { useReducer, useEffect, useCallback, useRef } from 'react';

// ============================================================================
// STATE TYPES
// ============================================================================

type OpenManusStatus = 'idle' | 'researching' | 'reviewing' | 'building' | 'completed' | 'error';

interface Message {
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp?: string;
}

interface ThoughtStep {
  thought: string;
  thoughtNumber: number;
  totalThoughts: number;
  timestamp: string;
}

interface Evidence {
  type: string;
  content: string;
  metadata?: any;
}

interface BrowserState {
  url: string;
  title: string;
  screenshot: string | null;
  rangoHints: any[];
}

interface ResearchMetadata {
  recommendation?: string;
  confidence?: number;
  reasoning?: string;
  performance_score?: number;
  ui_quality_score?: number;
}

interface SpecFiles {
  constitution_md: string;
  spec_md: string;
  plan_md: string;
  tasks_md: string;
  research_md: string;
  requirements_txt?: string;
}

interface FileTreeNode {
  name: string;
  type: 'file' | 'directory';
  path: string;
  children?: FileTreeNode[];
}

interface BuildTask {
  task_number: number;
  total_tasks: number;
  task_description: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
}

interface OpenManusState {
  status: OpenManusStatus;
  sessionId: string | null;

  // Chat & Reasoning
  messages: Message[];
  thoughts: ThoughtStep[];

  // Loop 1: Research Data
  evidence: Evidence[];
  researchMetadata: ResearchMetadata;
  browserState: BrowserState;
  vncUrl: string | null;
  // Research telemetry for UI side panels
  browserEvents: any[];
  researchProgress: any[];
  evidenceTimeline: any[];
  researchWarnings: any[];
  sequentialThinkingSteps: any[];

  // The Bridge: Spec Data
  researchSpec: SpecFiles | null;  // Golden copy from backend
  editedSpec: SpecFiles | null;    // User's tweaked version
  filePaths: Record<string, string> | null;  // File paths in Docker workspace
  workspaceDir: string | null;  // Session directory in Docker

  // Loop 2: Build Data
  fileTree: FileTreeNode[];
  terminalOutput: string;
  buildTasks: BuildTask[];

  // Error handling
  error: string | null;

  // View State
  currentView: 'browser' | 'terminal' | 'editor';
  currentFile: { filename: string; content: string } | null;

  // Human Input
  humanInputRequest: { question: string; session_id: string } | null;
}

// ============================================================================
// ACTIONS
// ============================================================================

type OpenManusAction =
  | { type: 'START_RESEARCH'; payload: { query: string } }
  | { type: 'CONTINUE_RESEARCH'; payload: { query: string } }
  | { type: 'PHASE_UPDATE'; payload: { phase: string; status: string; message?: string } }
  | { type: 'ASSISTANT_MESSAGE'; payload: { content: string; timestamp?: string } }
  | { type: 'RESEARCH_COMPLETE'; payload: { message?: string; timestamp?: string; evidence_count?: number } }
  | { type: 'ANALYST_INSIGHTS'; payload: ResearchMetadata }
  | { type: 'SPEC_FILE_GENERATED'; payload: { file: string; content: string } }
  | { type: 'SPECS_READY'; payload: { specs: SpecFiles; session_id: string; file_paths?: Record<string, string>; workspace_dir?: string } }
  | { type: 'UPDATE_EDITED_SPEC'; payload: { file: keyof SpecFiles; content: string } }
  | { type: 'START_BUILD' }
  | { type: 'BUILD_STARTED'; payload: { session_id: string } }
  | { type: 'TASK_STARTED'; payload: BuildTask }
  | { type: 'TERMINAL_OUTPUT'; payload: string }
  | { type: 'FILE_CREATED'; payload: { filename: string; content: string } }
  | { type: 'TASK_COMPLETE'; payload: BuildTask }
  | { type: 'EXECUTION_COMPLETE'; payload: { session_id: string } }
  | { type: 'THOUGHT_UPDATE'; payload: ThoughtStep }
  | { type: 'BROWSER_STATE_UPDATE'; payload: { url?: string; title?: string; screenshot?: string; rango_hints?: any[]; rangoHints?: any[] } }
  | { type: 'VNC_READY'; payload: { url: string } }
  | { type: 'EVIDENCE_COLLECTED'; payload: Evidence }
  | { type: 'BROWSER_EVENT'; payload: any }
  | { type: 'RESEARCH_PROGRESS_EVENT'; payload: any }
  | { type: 'RESEARCH_WARNING'; payload: any }
  | { type: 'SEQUENTIAL_THINKING_EVENT'; payload: any }
  | { type: 'EVIDENCE_TIMELINE_APPEND'; payload: any }
  | { type: 'AGENT_VIEW'; payload: { view: 'browser' | 'terminal' | 'editor' } }
  | { type: 'HUMAN_INPUT_REQUEST'; payload: { question: string; session_id: string } }
  | { type: 'HUMAN_INPUT_SUBMITTED' }
  | { type: 'ERROR'; payload: { error: string } }
  | { type: 'RESET' };

// ============================================================================
// REDUCER
// ============================================================================

const initialState: OpenManusState = {
  status: 'idle',
  sessionId: null,
  messages: [],
  thoughts: [],
  evidence: [],
  researchMetadata: {},
  browserState: {
    url: '',
    title: '',
    screenshot: null,
    rangoHints: [],
  },
  vncUrl: null,
  browserEvents: [],
  researchProgress: [],
  evidenceTimeline: [],
  researchWarnings: [],
  sequentialThinkingSteps: [],
  researchSpec: null,
  editedSpec: null,
  filePaths: null,
  workspaceDir: null,
  fileTree: [],
  terminalOutput: '',
  buildTasks: [],
  error: null,
  currentView: 'terminal',
  currentFile: null,
  humanInputRequest: null,
};

function openManusReducer(state: OpenManusState, action: OpenManusAction): OpenManusState {
  switch (action.type) {
    case 'START_RESEARCH':
      return {
        ...initialState,
        status: 'researching',
        messages: [
          { role: 'user', content: action.payload.query, timestamp: new Date().toISOString() }
        ],
      };

    case 'CONTINUE_RESEARCH':
      return {
        ...state,
        status: 'researching',
        messages: [
          ...state.messages,
          { role: 'user', content: action.payload.query, timestamp: new Date().toISOString() }
        ],
      };

    case 'PHASE_UPDATE':
      if (action.payload.phase === 'research') {
        return { ...state, status: 'researching' };
      }
      if (action.payload.phase === 'analysis') {
        return { ...state, status: 'researching' }; // Still in research phase
      }
      return state;

    case 'ASSISTANT_MESSAGE':
      return {
        ...state,
        messages: [
          ...state.messages,
          {
            role: 'assistant',
            content: action.payload.content,
            timestamp: action.payload.timestamp || new Date().toISOString()
          }
        ]
      };

    case 'RESEARCH_COMPLETE': {
      // Only add if there's a distinct completion message that isn't already streamed
      // But usually we rely on ASSISTANT_MESSAGE for the final summary now.
      // We keep this for backward compatibility or specific system announcements.
      const message = action.payload.message || "Research completed successfully.";
      return {
        ...state,
        messages: [
          ...state.messages,
          {
            role: 'assistant',
            content: message,
            timestamp: action.payload.timestamp || new Date().toISOString()
          }
        ]
      };
    }

    case 'ANALYST_INSIGHTS':
      return {
        ...state,
        researchMetadata: action.payload,
      };

    case 'SPEC_FILE_GENERATED':
      return {
        ...state,
        currentFile: {
          filename: action.payload.file,
          content: action.payload.content
        },
        // Optionally switch to editor view when a file is generated
        currentView: 'editor'
      };

    case 'AGENT_VIEW':
      return {
        ...state,
        currentView: action.payload.view
      };

    case 'SPECS_READY':
      return {
        ...state,
        status: 'reviewing',
        sessionId: action.payload.session_id,
        researchSpec: action.payload.specs,
        editedSpec: action.payload.specs, // Initialize for editing
        filePaths: action.payload.file_paths || null,
        workspaceDir: action.payload.workspace_dir || null,
      };

    case 'UPDATE_EDITED_SPEC':
      if (!state.editedSpec) return state;
      return {
        ...state,
        editedSpec: {
          ...state.editedSpec,
          [action.payload.file]: action.payload.content,
        },
      };

    case 'START_BUILD':
      return {
        ...state,
        status: 'building',
      };

    case 'BUILD_STARTED':
      return {
        ...state,
        status: 'building',
        sessionId: action.payload.session_id,
      };

    case 'TASK_STARTED':
      // Add or update task
      const existingTaskIndex = state.buildTasks.findIndex(
        t => t.task_number === action.payload.task_number
      );

      if (existingTaskIndex >= 0) {
        const updatedTasks = [...state.buildTasks];
        updatedTasks[existingTaskIndex] = { ...action.payload, status: 'running' };
        return { ...state, buildTasks: updatedTasks };
      } else {
        return {
          ...state,
          buildTasks: [...state.buildTasks, { ...action.payload, status: 'running' }],
        };
      }

    case 'TERMINAL_OUTPUT':
      return {
        ...state,
        terminalOutput: state.terminalOutput + action.payload,
      };

    case 'FILE_CREATED':
      // Add file to tree (simplified - real version would parse path)
      const newFile: FileTreeNode = {
        name: action.payload.filename,
        type: 'file',
        path: action.payload.filename,
      };
      return {
        ...state,
        fileTree: [...state.fileTree, newFile],
        currentFile: {
          filename: action.payload.filename,
          content: action.payload.content
        },
        currentView: 'editor'
      };

    case 'TASK_COMPLETE':
      const taskIndex = state.buildTasks.findIndex(
        t => t.task_number === action.payload.task_number
      );

      if (taskIndex >= 0) {
        const updatedTasks = [...state.buildTasks];
        updatedTasks[taskIndex] = { ...action.payload, status: 'completed' };
        return { ...state, buildTasks: updatedTasks };
      }
      return state;

    case 'EXECUTION_COMPLETE':
      return {
        ...state,
        status: 'completed',
      };

    case 'THOUGHT_UPDATE':
      return {
        ...state,
        thoughts: [...state.thoughts, action.payload],
      };

    case 'BROWSER_STATE_UPDATE':
      return {
        ...state,
        browserState: {
          url: action.payload.url || state.browserState.url,
          title: action.payload.title || state.browserState.title,
          screenshot: action.payload.screenshot || state.browserState.screenshot,
          rangoHints: action.payload.rango_hints || action.payload.rangoHints || [],
        },
      };

    case 'VNC_READY':
      return {
        ...state,
        vncUrl: action.payload.url,
      };

    case 'EVIDENCE_COLLECTED':
      return {
        ...state,
        evidence: [...state.evidence, action.payload],
      };

    case 'BROWSER_EVENT':
      return {
        ...state,
        browserEvents: [...state.browserEvents, action.payload],
      };

    case 'RESEARCH_WARNING':
      return {
        ...state,
        researchWarnings: [...state.researchWarnings, action.payload],
      };

    case 'RESEARCH_PROGRESS_EVENT': {
      const ev: any = action.payload;
      let description: string;
      try {
        const rawDescription = ev.description
          || ev.message
          || (ev.phase ? `${ev.phase} progress` : 'Progress update');
        description = typeof rawDescription === 'object'
          ? JSON.stringify(rawDescription)
          : String(rawDescription);
      } catch {
        description = 'Research progress update';
      }

      let rawProgress: number | null = null;
      if (typeof ev.progress === 'number') {
        rawProgress = ev.progress;
      } else if (typeof ev.percent === 'number') {
        rawProgress = ev.percent;
      } else if (typeof ev.progress === 'string') {
        const parsed = parseFloat(ev.progress);
        rawProgress = Number.isFinite(parsed) ? parsed : null;
      }

      const progressValue = Number.isFinite(rawProgress as number) ? (rawProgress as number) : null;

      let step = ev.step ?? ev.phase ?? description;
      if (ev.synthesis_status) {
        step = `Synthesis: ${ev.synthesis_status}`;
      }

      const item = {
        step,
        phase: ev.phase,
        progress: progressValue,
        description,
        timestamp: new Date().toISOString(),
        _rawData: {
          synthesis_status: ev.synthesis_status,
          missing_requirements: ev.missing_requirements,
          recommendations: ev.recommendations,
        },
      };

      return {
        ...state,
        researchProgress: [...state.researchProgress, item],
      };
    }

    case 'SEQUENTIAL_THINKING_EVENT': {
      const ev: any = action.payload;
      const stepPayload = ev.step || {};
      const content =
        ev.content ??
        stepPayload.thought ??
        stepPayload.summary ??
        stepPayload.content ??
        '';

      const stepRecord: any = {
        thought_number: stepPayload.thought_number ?? ev.thought_number ?? (state.sequentialThinkingSteps.length + 1),
        total_thoughts: stepPayload.total_thoughts ?? ev.total_thoughts ?? ev.total ?? null,
        content,
        session_id: stepPayload.session_id ?? ev.session_id ?? null,
        next_thought_needed: stepPayload.next_thought_needed ?? ev.next_thought_needed,
        timestamp: ev.timestamp ?? stepPayload.timestamp ?? new Date().toISOString(),
      };

      const existingIndex = state.sequentialThinkingSteps.findIndex((existing: any) => {
        if (stepRecord.session_id && existing.session_id) {
          return (
            existing.session_id === stepRecord.session_id &&
            existing.thought_number === stepRecord.thought_number
          );
        }
        return existing.thought_number === stepRecord.thought_number;
      });

      let updatedSteps: any[];
      if (existingIndex >= 0) {
        updatedSteps = [...state.sequentialThinkingSteps];
        updatedSteps[existingIndex] = { ...updatedSteps[existingIndex], ...stepRecord };
      } else {
        updatedSteps = [...state.sequentialThinkingSteps, stepRecord];
      }

      const seqEvent = {
        type: 'sequential_thinking',
        thought_number: stepRecord.thought_number,
        total_thoughts: stepRecord.total_thoughts,
        content: stepRecord.content,
        session_id: stepRecord.session_id,
        next_thought_needed: stepRecord.next_thought_needed,
        timestamp: stepRecord.timestamp,
      };

      return {
        ...state,
        sequentialThinkingSteps: updatedSteps.sort(
          (a: any, b: any) => (a.thought_number ?? 0) - (b.thought_number ?? 0)
        ),
        browserEvents: [...state.browserEvents, seqEvent],
      };
    }

    case 'EVIDENCE_TIMELINE_APPEND': {
      const items = Array.isArray(action.payload) ? action.payload : [action.payload];
      return {
        ...state,
        evidenceTimeline: [...state.evidenceTimeline, ...items],
      };
    }

    case 'HUMAN_INPUT_REQUEST':
      return {
        ...state,
        humanInputRequest: action.payload,
      };

    case 'HUMAN_INPUT_SUBMITTED':
      return {
        ...state,
        humanInputRequest: null,
      };

    case 'ERROR':
      return {
        ...state,
        status: 'error',
        error: action.payload.error,
      };

    case 'RESET':
      return initialState;

    default:
      return state;
  }
}

// ============================================================================
// MAIN HOOK
// ============================================================================

export function useOpenManus() {
  const [state, dispatch] = useReducer(openManusReducer, initialState);

  // Refs for SSE and WebSocket connections
  const researchEventSourceRef = useRef<EventSource | null>(null);
  const buildEventSourceRef = useRef<EventSource | null>(null);
  const terminalWebSocketRef = useRef<WebSocket | null>(null);

  // ============================================================================
  // TWEAK 1: WebSocket Management
  // ============================================================================

  /**
   * Automatic Terminal Connection when status transitions to 'building'
   * This is the "Nervous System" (terminal) connecting when the "Brain" starts building
   */
  useEffect(() => {
    let ws: WebSocket | null = null;

    if (state.status === 'building' && state.sessionId) {
      // Connect to terminal WebSocket (shared manus-sandbox container)
      const wsUrl = `ws://localhost:8002/api/terminal-ws`;

      console.log(`🔌 Connecting terminal WebSocket for session: ${state.sessionId}`);
      ws = new WebSocket(wsUrl);

      // Once connected, cd into session directory
      ws.onopen = () => {
        console.log('✅ Terminal WebSocket connected');
        // Navigate to session-specific workspace
        const sessionDir = state.workspaceDir || `/workspace/session_${state.sessionId}`;
        if (ws) {
          ws.send(`cd ${sessionDir}\n`);
        }
      };

      ws.onmessage = (event) => {
        // Dispatch terminal output to reducer
        dispatch({ type: 'TERMINAL_OUTPUT', payload: event.data });
      };

      ws.onerror = (error) => {
        console.error('❌ Terminal WebSocket error:', error);
      };

      ws.onclose = () => {
        console.log('🔌 Terminal WebSocket closed');
      };

      terminalWebSocketRef.current = ws;
    }

    // Cleanup on status change or unmount
    return () => {
      if (ws) {
        ws.close();
        terminalWebSocketRef.current = null;
      }
    };
  }, [state.status, state.sessionId]);
  // =========================================================================
  // RESEARCH FLOW
  // =========================================================================

  const startResearch = useCallback(async (query: string, sessionId?: string) => {
    const activeSessionId = sessionId || state.sessionId;
    const isContinuation = !!activeSessionId && (state.status === 'researching' || state.status === 'idle'); // Allow idle for explicit session resume

    if (isContinuation) {
      dispatch({ type: 'CONTINUE_RESEARCH', payload: { query } });
    } else {
      dispatch({ type: 'START_RESEARCH', payload: { query } });
    }

    // Close any existing connections
    if (researchEventSourceRef.current) {
      researchEventSourceRef.current.close();
    }

    // Start SSE stream for research
    const baseUrl = `http://localhost:8002/api/research/with_analysis`;
    const params = new URLSearchParams({
      query: query,
      ...(activeSessionId ? { session_id: activeSessionId } : {})
    });

    const eventSource = new EventSource(`${baseUrl}?${params.toString()}`);

    console.log('🔌 EventSource opened:', eventSource.url);

    eventSource.onopen = () => {
      console.log('✅ EventSource connection established');
    };

    eventSource.onerror = (err) => {
      console.error('❌ EventSource error:', err);
    };

    // Listen for normal text messages from the assistant (Clarifying questions, updates)
    eventSource.addEventListener('assistant_message', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'ASSISTANT_MESSAGE', payload: data });
    });

    eventSource.addEventListener('phase', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'PHASE_UPDATE', payload: data });
    });

    eventSource.addEventListener('research_complete', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'RESEARCH_COMPLETE', payload: data });
    });

    eventSource.addEventListener('analyst_insights', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'ANALYST_INSIGHTS', payload: data });
    });

    eventSource.addEventListener('spec_file_generated', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'SPEC_FILE_GENERATED', payload: data });
    });

    eventSource.addEventListener('browser_state', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'BROWSER_STATE_UPDATE', payload: data });
    });

    eventSource.addEventListener('agent_view', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'AGENT_VIEW', payload: data });
    });

    eventSource.addEventListener('vnc_ready', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      console.log('📺 VNC_READY event received:', data);
      console.log('📺 Setting vncUrl to:', data.url);
      dispatch({ type: 'VNC_READY', payload: data });
    });

    eventSource.addEventListener('evidence_collected', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'EVIDENCE_COLLECTED', payload: data });
    });

    eventSource.addEventListener('sequential_thinking', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'SEQUENTIAL_THINKING_EVENT', payload: data });
    });

    eventSource.addEventListener('browser_action', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      const event = {
        ...data,
        type: 'browser_action',
        timestamp: new Date().toISOString(),
      };
      dispatch({ type: 'BROWSER_EVENT', payload: event });
    });

    eventSource.addEventListener('research_progress', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'RESEARCH_PROGRESS_EVENT', payload: data });
    });

    eventSource.addEventListener('file_created', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'FILE_CREATED', payload: data });
    });

    eventSource.addEventListener('evidence_snapshot', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      const items = Array.isArray(data.items) ? data.items : [];
      const stamped = items.map((item: any) => ({
        ...item,
        timestamp: new Date().toISOString(),
      }));
      dispatch({ type: 'EVIDENCE_TIMELINE_APPEND', payload: stamped });
    });

    eventSource.addEventListener('awaiting_approval', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'SPECS_READY', payload: data });
      eventSource.close();
      researchEventSourceRef.current = null;
    });

    eventSource.addEventListener('human_input_request', (e) => {
      const data = JSON.parse((e as MessageEvent).data);
      dispatch({ type: 'HUMAN_INPUT_REQUEST', payload: data });
      // The backend stops streaming after this event, so we close the connection
      // The user will re-initiate via submitHumanInput
      eventSource.close();
      researchEventSourceRef.current = null;
    });

    eventSource.addEventListener('error', (e) => {
      const payload = (e as any).data ? JSON.parse((e as any).data) : {};
      dispatch({ type: 'ERROR', payload: { error: payload.error || 'Research failed' } });
      eventSource.close();
      researchEventSourceRef.current = null;
    });

    researchEventSourceRef.current = eventSource;
  }, [state.sessionId, state.status]);

  // =========================================================================
  // HUMAN INPUT
  // =========================================================================

  const submitHumanInput = useCallback(async (answer: string) => {
    if (!state.humanInputRequest) return;

    const { session_id, question } = state.humanInputRequest;

    // 1. Submit the answer to the backend (for logging/ack)
    try {
      await fetch('/api/research/human_input', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id, answer }),
      });
    } catch (e) {
      console.error('Failed to submit human input:', e);
    }

    // 2. Clear the request state
    dispatch({ type: 'HUMAN_INPUT_SUBMITTED' });

    // 3. Resume research by re-calling startResearch with the answer appended
    // We treat this as a continuation of the conversation
    // The backend will see the new message and continue
    // We construct a "continuation query" that includes the answer context
    const continuationQuery = `[Answer to "${question}"]: ${answer}`;

    // Call startResearch to resume the stream
    // We pass the existing session_id to maintain context
    startResearch(continuationQuery, session_id);

  }, [state.humanInputRequest, startResearch]);

  // =========================================================================
  // SPEC EDITING
  // =========================================================================

  const updateEditedSpec = useCallback((file: keyof SpecFiles, content: string) => {
    dispatch({ type: 'UPDATE_EDITED_SPEC', payload: { file, content } });
  }, []);

  // =========================================================================
  // BUILD FLOW
  // =========================================================================

  const buildSpecs = useCallback(async () => {
    if (!state.editedSpec || !state.sessionId) {
      console.error('Cannot build: No edited spec or session ID');
      return;
    }

    dispatch({ type: 'START_BUILD' });

    // Close any existing build connections (reserved for future EventSource usage)
    if (buildEventSourceRef.current) {
      buildEventSourceRef.current.close();
    }

    try {
      // STEP 1: Save the specs to disk (The "Safety" Step)
      console.log('💾 Saving specs before execution...');
      const saveResponse = await fetch('/api/specs/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: state.sessionId,
          constitution_md: state.editedSpec.constitution_md,
          spec_md: state.editedSpec.spec_md,
          plan_md: state.editedSpec.plan_md,
          tasks_md: state.editedSpec.tasks_md,
          research_md: state.editedSpec.research_md,
          requirements_txt: state.editedSpec.requirements_txt || "",
        }),
      });

      if (!saveResponse.ok) {
        throw new Error('Failed to save specs');
      }
      console.log('✅ Specs saved successfully');

      // STEP 2: Execute by ID (The "Lean Payload" Step)
      console.log('🚀 Triggering execution...');
      const response = await fetch('/api/execute-specs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: state.sessionId, // ONLY the ID
        }),
      });

      if (!response.ok) {
        if (response.status === 409) {
          throw new Error('Build already in progress');
        }
        throw new Error('Failed to start build');
      }

      // Parse SSE-like stream from response body
      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) {
        throw new Error('No response stream');
      }

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));

              switch (data.type) {
                case 'build_started':
                  dispatch({ type: 'BUILD_STARTED', payload: data });
                  break;
                case 'task_started':
                  dispatch({ type: 'TASK_STARTED', payload: data });
                  break;
                case 'terminal_output':
                  // We might receive some output here, but main output is via WebSocket
                  if (data.content) {
                    dispatch({ type: 'TERMINAL_OUTPUT', payload: data.content });
                  }
                  break;
                case 'file_created':
                  dispatch({ type: 'FILE_CREATED', payload: data });
                  break;
                case 'task_complete':
                  dispatch({ type: 'TASK_COMPLETE', payload: data });
                  break;
                case 'execution_complete':
                  dispatch({ type: 'EXECUTION_COMPLETE', payload: data });
                  break;
                case 'error':
                  dispatch({ type: 'ERROR', payload: { error: data.error } });
                  break;
              }
            } catch (e) {
              console.error('Failed to parse build SSE event:', e);
            }
          }
        }
      }
    } catch (error: any) {
      console.error('Build failed:', error);
      dispatch({ type: 'ERROR', payload: { error: error.message || 'Build failed' } });
    }
  }, [state.editedSpec, state.sessionId]);

  // =========================================================================
  // TERMINAL INPUT (For xterm.js)
  // =========================================================================

  const sendTerminalInput = useCallback((data: string) => {
    if (terminalWebSocketRef.current?.readyState === WebSocket.OPEN) {
      terminalWebSocketRef.current.send(data);
    } else {
      console.warn('Terminal WebSocket not connected');
    }
  }, []);

  // =========================================================================
  // RETURN API
  // =========================================================================

  const {
    status,
    sessionId,
    messages,
    thoughts,
    evidence,
    researchMetadata,
    browserState,
    vncUrl,
    browserEvents,
    researchProgress,
    evidenceTimeline,
    researchWarnings,
    sequentialThinkingSteps,
    researchSpec,
    editedSpec,
    filePaths,
    workspaceDir,
    fileTree,
    terminalOutput,
    buildTasks,
    error,
    humanInputRequest,
  } = state;

  const phase: string = status === 'building'
    ? 'build'
    : status === 'completed'
      ? 'done'
      : status;

  const isProcessing = status === 'researching' || status === 'building';

  const citationSnapshot = (() => {
    const totalEvidence = evidenceTimeline.length;
    const citedItems = evidenceTimeline.filter((item: any) => item.citation_key);
    const highQuality = citedItems.filter(
      (item: any) => typeof item.quality_score === 'number' && item.quality_score >= 0.7
    );
    const citationCount = citedItems.length;
    const coverageRatio = totalEvidence > 0 ? citationCount / totalEvidence : 0;

    return {
      totalEvidence,
      highQualityEvidence: highQuality.length,
      citationCount,
      coverageRatio,
    };
  })();

  // Use state-managed view and file
  const { currentView, currentFile } = state;

  const approvalRequired = null;
  const approvedDocuments: Record<string, any> = {};

  const submitBuildTask = buildSpecs;
  const handleApprove = () => { };
  const handleReject = () => { };

  return {
    // Core status
    phase,
    isProcessing,
    currentView,
    currentFile,

    // Compatibility fields for Sidebar/ChatView/ApprovalModal
    planSteps: [] as any[],
    approvalRequired,
    approvedDocuments,
    fileTree,
    vncUrl,
    browserEvents,
    researchProgress,
    evidenceTimeline,
    researchWarnings,
    sequentialThinkingSteps,
    researchSpec,
    editedSpec,
    citationSnapshot,
    filePaths,
    workspaceDir,
    error,

    // Extra state if needed later
    status,
    sessionId,
    messages,
    thoughts,
    evidence,
    researchMetadata,
    browserState,
    terminalOutput,
    buildTasks,

    // Actions
    startResearch,
    updateEditedSpec,
    submitBuildTask,
    handleApprove,
    handleReject,
    sendTerminalInput,
    submitHumanInput,
    humanInputRequest,

    // Utility
    reset: () => dispatch({ type: 'RESET' }),
  };
}
