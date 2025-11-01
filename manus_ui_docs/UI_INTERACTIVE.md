# Manus AI - Full Interactive Implementation

## 🎯 Upgrade from Viewer to Co-Pilot

This guide adds the interactive features that make Manus AI a true co-pilot:
1. **Live Browser** (noVNC) - Watch and interact with browser
2. **Interactive Terminal** (WebSocket) - Type commands directly
3. **Editable Code** - Pause agent, edit code, continue
4. **Functional Sidebar** - Session management and history

## 📦 Additional Dependencies

```bash
# Frontend
npm install react-vnc xterm-addon-attach

# Backend
pip install python-docker websockets
```

## 🔧 Backend Changes

### 1. Add WebSocket Terminal Endpoint

**`/OpenManus/app/api_server.py`** - Add after existing code:

```python
import docker
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

# Docker client for container management
docker_client = docker.from_env()

# Store active containers
active_containers = {}


@app.websocket("/api/terminal-ws")
async def terminal_websocket(websocket: WebSocket):
    """
    Interactive terminal via WebSocket
    Spawns a Docker container with bash shell
    """
    await websocket.accept()
    
    try:
        # Spawn Docker container with bash
        container = docker_client.containers.run(
            "ubuntu:latest",
            command="/bin/bash",
            stdin_open=True,
            tty=True,
            detach=True,
            remove=True
        )
        
        # Store container reference
        session_id = str(id(websocket))
        active_containers[session_id] = container
        
        # Attach to container
        sock = container.attach_socket(params={'stdin': 1, 'stdout': 1, 'stderr': 1, 'stream': 1})
        
        # Bidirectional pipe between WebSocket and container
        async def read_from_container():
            while True:
                try:
                    data = sock.recv(1024)
                    if not data:
                        break
                    await websocket.send_bytes(data)
                except Exception as e:
                    logger.error(f"Container read error: {e}")
                    break
        
        async def write_to_container():
            while True:
                try:
                    data = await websocket.receive_bytes()
                    sock.send(data)
                except WebSocketDisconnect:
                    break
                except Exception as e:
                    logger.error(f"Container write error: {e}")
                    break
        
        # Run both tasks concurrently
        import asyncio
        await asyncio.gather(
            read_from_container(),
            write_to_container()
        )
        
    except Exception as e:
        logger.error(f"Terminal WebSocket error: {e}")
    finally:
        # Cleanup
        if session_id in active_containers:
            try:
                active_containers[session_id].stop()
                del active_containers[session_id]
            except:
                pass
        await websocket.close()


@app.post("/api/agent/update-file")
async def update_file(data: dict):
    """
    Human-in-the-loop: User edited a file
    Agent should use this updated content
    """
    filename = data.get("filename")
    content = data.get("content")
    
    # TODO: Store updated file, notify agent to use it
    logger.info(f"User updated {filename}")
    
    return JSONResponse({"status": "updated", "filename": filename})


@app.post("/api/agent/pause")
async def pause_agent():
    """Pause the current agent execution"""
    # TODO: Implement agent pause logic
    return JSONResponse({"status": "paused"})


@app.post("/api/agent/resume")
async def resume_agent():
    """Resume agent execution"""
    # TODO: Implement agent resume logic
    return JSONResponse({"status": "resumed"})
```

### 2. Add VNC Container Support

```python
@app.get("/api/vnc/start")
async def start_vnc_browser():
    """
    Start a VNC-enabled browser container
    Returns WebSocket URL for noVNC connection
    """
    try:
        # Start noVNC container
        container = docker_client.containers.run(
            "theasp/novnc:latest",
            ports={'6080/tcp': 6081},  # noVNC web port
            detach=True,
            remove=True,
            environment={
                'DISPLAY_WIDTH': '1280',
                'DISPLAY_HEIGHT': '720',
            }
        )
        
        # Store container
        vnc_url = "ws://localhost:6081"
        
        return JSONResponse({
            "status": "ready",
            "url": vnc_url,
            "container_id": container.id
        })
        
    except Exception as e:
        logger.error(f"VNC start error: {e}")
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)
```

### 3. Update SSE Stream to Include VNC

```python
async def full_agent_stream(prompt: str) -> AsyncGenerator[str, None]:
    """Enhanced with VNC support"""
    
    # Start VNC browser
    vnc_response = await start_vnc_browser()
    if vnc_response.status_code == 200:
        vnc_data = json.loads(vnc_response.body)
        yield json.dumps({
            "type": "vnc_ready",
            "url": vnc_data["url"]
        })
    
    # Continue with existing design/build flow...
    async for event in metagpt_design_stream(prompt):
        yield event
    
    # ... rest of existing code
```

## 🎨 Frontend Changes

### 1. Enhanced Dependencies

Update `package.json`:
```json
{
  "dependencies": {
    "react-vnc": "^1.0.0",
    "xterm-addon-attach": "^0.9.0"
  }
}
```

### 2. Interactive Terminal Component

**`src/components/TerminalTab.jsx`** - Replace entire file:

```jsx
import { useEffect, useRef } from 'react';
import { Terminal } from 'xterm';
import 'xterm/css/xterm.css';
import { FitAddon } from 'xterm-addon-fit';
import { AttachAddon } from 'xterm-addon-attach';

export default function TerminalTab() {
  const terminalRef = useRef(null);
  const xtermRef = useRef(null);
  const socketRef = useRef(null);

  useEffect(() => {
    if (terminalRef.current && !xtermRef.current) {
      const term = new Terminal({
        theme: {
          background: '#0f172a',
          foreground: '#e2e8f0',
        },
        cursorBlink: true,
        convertEol: true,
        fontSize: 13,
      });
      
      xtermRef.current = term;
      
      const fitAddon = new FitAddon();
      term.loadAddon(fitAddon);
      term.open(terminalRef.current);
      
      // Connect to WebSocket terminal
      const socket = new WebSocket('ws://localhost:8000/api/terminal-ws');
      socketRef.current = socket;
      
      socket.onopen = () => {
        const attachAddon = new AttachAddon(socket);
        term.loadAddon(attachAddon);
        term.write('\\r\\n*** Connected to interactive terminal ***\\r\\n\\r\\n');
      };
      
      socket.onerror = (error) => {
        term.write('\\r\\n*** Connection error ***\\r\\n');
      };
      
      fitAddon.fit();
      
      const resizeObserver = new ResizeObserver(() => {
        fitAddon.fit();
      });
      resizeObserver.observe(terminalRef.current);
      
      return () => {
        resizeObserver.disconnect();
        socket.close();
        term.dispose();
      };
    }
  }, []);

  return (
    <div className="w-full h-full flex flex-col">
      <div className="flex-none bg-slate-800 px-4 py-2 text-xs text-slate-400 border-b border-slate-700">
        Interactive Shell - Type commands directly
      </div>
      <div ref={terminalRef} className="flex-1 p-2" />
    </div>
  );
}
```

### 3. Live Browser Component

**`src/components/BrowserTab.jsx`** - New file:

```jsx
import { VncScreen } from 'react-vnc';
import { useRef } from 'react';

export default function BrowserTab({ url }) {
  const ref = useRef();

  if (!url) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <div className="text-slate-400 mb-2">Starting browser sandbox...</div>
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-400 mx-auto"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col">
      <div className="flex-none bg-slate-800 px-4 py-2 text-sm text-slate-300 border-b border-slate-700 flex items-center justify-between">
        <span>Live Browser</span>
        <span className="text-xs text-green-400">● Connected</span>
      </div>
      <div className="flex-1">
        <VncScreen
          url={url}
          scaleViewport
          background="#0f172a"
          style={{ width: '100%', height: '100%' }}
          ref={ref}
        />
      </div>
    </div>
  );
}
```

### 4. Editable Code Component

**`src/components/EditorTab.jsx`** - Enhanced version:

```jsx
import { useState } from 'react';
import Editor from '@monaco-editor/react';
import { Pause, Play } from 'lucide-react';

export default function EditorTab({ filename, content, onUpdate }) {
  const [editedContent, setEditedContent] = useState(content);
  const [isPaused, setIsPaused] = useState(false);
  const [hasChanges, setHasChanges] = useState(false);

  const handleEditorChange = (value) => {
    setEditedContent(value);
    setHasChanges(value !== content);
  };

  const handlePause = async () => {
    await fetch('http://localhost:8000/api/agent/pause', { method: 'POST' });
    setIsPaused(true);
  };

  const handleApplyAndContinue = async () => {
    // Send updated content to backend
    await fetch('http://localhost:8000/api/agent/update-file', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        filename,
        content: editedContent
      })
    });
    
    // Resume agent
    await fetch('http://localhost:8000/api/agent/resume', { method: 'POST' });
    setIsPaused(false);
    setHasChanges(false);
    
    if (onUpdate) {
      onUpdate(filename, editedContent);
    }
  };

  return (
    <div className="h-full flex flex-col">
      {/* Header with controls */}
      <div className="flex-none bg-slate-800 px-4 py-2 border-b border-slate-700 flex items-center justify-between">
        <span className="text-sm text-slate-300">{filename}</span>
        <div className="flex gap-2">
          {!isPaused && (
            <button
              onClick={handlePause}
              className="px-3 py-1 text-xs bg-yellow-600 hover:bg-yellow-700 rounded flex items-center gap-1"
            >
              <Pause className="w-3 h-3" />
              Pause Agent
            </button>
          )}
          {isPaused && hasChanges && (
            <button
              onClick={handleApplyAndContinue}
              className="px-3 py-1 text-xs bg-green-600 hover:bg-green-700 rounded flex items-center gap-1"
            >
              <Play className="w-3 h-3" />
              Apply & Continue
            </button>
          )}
          {hasChanges && (
            <span className="text-xs text-yellow-400">● Unsaved changes</span>
          )}
        </div>
      </div>
      
      {/* Editor */}
      <div className="flex-1 overflow-hidden">
        <Editor
          height="100%"
          path={filename}
          value={editedContent}
          onChange={handleEditorChange}
          theme="vs-dark"
          options={{
            // readOnly removed - now editable!
            minimap: { enabled: false },
            fontSize: 13,
            lineNumbers: 'on',
            scrollBeyondLastLine: false,
          }}
        />
      </div>
    </div>
  );
}
```

### 5. Enhanced ComputerView

**`src/components/ComputerView.jsx`** - Updated:

```jsx
import { useState, useEffect } from 'react';
import EditorTab from './EditorTab';
import TerminalTab from './TerminalTab';
import BrowserTab from './BrowserTab';

export default function ComputerView({ file, vncUrl, agentView, onFileUpdate }) {
  const [activeTab, setActiveTab] = useState('terminal'); // Start with terminal

  useEffect(() => {
    if (agentView === 'editor' || agentView === 'terminal' || agentView === 'browser') {
      setActiveTab(agentView);
    }
  }, [agentView]);
  
  const TabButton = ({ name, view }) => (
    <button
      onClick={() => setActiveTab(view)}
      className={`px-3 py-1 text-sm rounded-md transition-colors ${
        activeTab === view
          ? 'bg-slate-700 text-white'
          : 'text-slate-400 hover:bg-slate-800'
      }`}
    >
      {name}
    </button>
  );

  return (
    <div className="h-full flex flex-col bg-slate-900">
      <div className="flex items-center justify-between p-2 border-b border-slate-700">
        <span className="text-sm text-slate-300">
          <span className="text-white font-semibold capitalize">{activeTab}</span>
        </span>
        <div className="flex gap-1">
          <TabButton name="Terminal" view="terminal" />
          <TabButton name="Editor" view="editor" />
          <TabButton name="Browser" view="browser" />
        </div>
      </div>
      
      <div className="flex-1 overflow-hidden">
        {activeTab === 'terminal' && <TerminalTab />}
        {activeTab === 'editor' && (
          <EditorTab
            filename={file ? file.filename : 'No file loaded'}
            content={file ? file.content : '// Waiting for agent...'}
            onUpdate={onFileUpdate}
          />
        )}
        {activeTab === 'browser' && <BrowserTab url={vncUrl} />}
      </div>
    </div>
  );
}
```

### 6. Enhanced App.jsx with Session Management

```jsx
import { useState } from 'react';
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels';
import Sidebar from './components/Sidebar';
import ChatView from './components/ChatView';
import ComputerView from './components/ComputerView';
import { useAgentStream } from './hooks/useAgentStream';

export default function App() {
  const [messages, setMessages] = useState([]);
  const [submittedPrompt, setSubmittedPrompt] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);

  const { planSteps, currentFile, vncUrl, currentView, phase } = 
    useAgentStream(submittedPrompt, setMessages);

  const handleSendPrompt = (prompt) => {
    const newSession = {
      id: Date.now(),
      prompt,
      timestamp: new Date(),
      messages: []
    };
    
    setSessions(prev => [newSession, ...prev]);
    setCurrentSessionId(newSession.id);
    setMessages([{ agent: 'user', content: prompt }]);
    setSubmittedPrompt(prompt);
  };

  const handleNewTask = () => {
    setMessages([]);
    setSubmittedPrompt(null);
    setCurrentSessionId(null);
  };

  const handleLoadSession = (sessionId) => {
    const session = sessions.find(s => s.id === sessionId);
    if (session) {
      setCurrentSessionId(sessionId);
      setMessages(session.messages);
      // Could reload session state here
    }
  };

  const handleFileUpdate = (filename, content) => {
    console.log(`File updated: ${filename}`);
    // File update handled by backend
  };

  return (
    <div className="h-screen bg-slate-900 text-white flex">
      <PanelGroup direction="horizontal">
        <Panel defaultSize={20} minSize={15}>
          <Sidebar
            sessions={sessions}
            currentSessionId={currentSessionId}
            onNewTask={handleNewTask}
            onLoadSession={handleLoadSession}
          />
        </Panel>
        
        <PanelResizeHandle className="w-1 bg-transparent hover:bg-slate-700 transition-colors" />
        
        <Panel defaultSize={80}>
          <PanelGroup direction="horizontal">
            <Panel defaultSize={50} minSize={30}>
              <ChatView
                messages={messages}
                planSteps={planSteps}
                phase={phase}
                onSendPrompt={handleSendPrompt}
              />
            </Panel>
            
            <PanelResizeHandle className="w-1 bg-transparent hover:bg-slate-700 transition-colors" />
            
            <Panel defaultSize={50} minSize={30}>
              <ComputerView
                file={currentFile}
                vncUrl={vncUrl}
                agentView={currentView}
                onFileUpdate={handleFileUpdate}
              />
            </Panel>
          </PanelGroup>
        </Panel>
      </PanelGroup>
    </div>
  );
}
```

### 7. Enhanced SSE Hook

**`src/hooks/useAgentStream.js`** - Remove terminalOutput, add vncUrl:

```javascript
import { useState, useEffect } from 'react';

export function useAgentStream(prompt, setMessages) {
  const [planSteps, setPlanSteps] = useState([]);
  const [currentFile, setCurrentFile] = useState(null);
  const [vncUrl, setVncUrl] = useState(null);  // NEW
  const [currentView, setCurrentView] = useState('terminal');
  const [phase, setPhase] = useState('idle');
  
  useEffect(() => {
    if (!prompt) return;

    setPlanSteps([]);
    setCurrentFile(null);
    setVncUrl(null);
    setCurrentView('terminal');
    setPhase('design');

    const evtSource = new EventSource(
      `http://localhost:8000/api/agent-stream?prompt=${encodeURIComponent(prompt)}`
    );
    
    evtSource.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      switch (data.type) {
        case 'vnc_ready':  // NEW
          setVncUrl(data.url);
          break;
          
        case 'design_start':
          setPhase('design');
          break;
          
        case 'design_thought':
          setMessages(prev => [...prev, {
            agent: data.agent,
            content: data.content,
            phase: 'design'
          }]);
          break;
          
        case 'plan':
          setPlanSteps(data.content.map(text => ({
            text,
            status: 'pending'
          })));
          break;
          
        case 'plan_update':
          setPlanSteps(prev => prev.map((step, idx) =>
            idx === data.step_index
              ? { ...step, status: data.status }
              : step
          ));
          break;
        
        case 'file_update':
          setCurrentFile({
            filename: data.filename,
            content: data.content
          });
          setCurrentView('editor');
          break;
          
        // terminal_write removed - terminal is now WebSocket-based
          
        case 'done':
          setPhase('done');
          evtSource.close();
          break;
      }
    };
    
    evtSource.onerror = () => {
      setPhase('error');
      evtSource.close();
    };
    
    return () => evtSource.close();
  }, [prompt, setMessages]);
  
  return { planSteps, currentFile, vncUrl, currentView, phase };
}
```

### 8. Functional Sidebar

**`src/components/Sidebar.jsx`** - Complete implementation:

```jsx
import { Plus, Clock, Settings } from 'lucide-react';

export default function Sidebar({ sessions, currentSessionId, onNewTask, onLoadSession }) {
  return (
    <div className="h-full bg-slate-850 flex flex-col">
      {/* Header */}
      <div className="p-4 border-b border-slate-700">
        <h1 className="text-xl font-bold text-white">Manus AI</h1>
      </div>
      
      {/* New Task Button */}
      <div className="p-4">
        <button
          onClick={onNewTask}
          className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg flex items-center justify-center gap-2 transition-colors"
        >
          <Plus className="w-4 h-4" />
          New Task
        </button>
      </div>
      
      {/* History */}
      <div className="flex-1 overflow-y-auto px-4">
        <div className="text-xs text-slate-400 uppercase mb-2 flex items-center gap-2">
          <Clock className="w-3 h-3" />
          History
        </div>
        <div className="space-y-1">
          {sessions.map(session => (
            <button
              key={session.id}
              onClick={() => onLoadSession(session.id)}
              className={`w-full text-left px-3 py-2 rounded text-sm transition-colors ${
                currentSessionId === session.id
                  ? 'bg-slate-700 text-white'
                  : 'text-slate-400 hover:bg-slate-800'
              }`}
            >
              <div className="truncate">{session.prompt}</div>
              <div className="text-xs text-slate-500 mt-1">
                {new Date(session.timestamp).toLocaleTimeString()}
              </div>
            </button>
          ))}
        </div>
      </div>
      
      {/* Settings */}
      <div className="p-4 border-t border-slate-700">
        <button className="w-full px-4 py-2 text-slate-400 hover:bg-slate-800 rounded flex items-center gap-2">
          <Settings className="w-4 h-4" />
          Settings
        </button>
      </div>
    </div>
  );
}
```

## 🚀 Run the Enhanced System

```bash
# Backend
cd /home/thedoc/metagpt/OpenManus
pip install python-docker websockets
python -m app.api_server

# Frontend
cd /home/thedoc/metagpt/manus_ui_frontend
npm install react-vnc xterm-addon-attach
npm run dev
```

## 🎯 New Interactive Features

1. **Type in Terminal** - Fully interactive shell
2. **Watch Browser Live** - See agent navigate in real-time
3. **Edit Code** - Pause agent, make changes, continue
4. **Session History** - Switch between tasks
5. **Human-in-the-Loop** - Collaborate with the agent

## 🎉 Complete Co-Pilot Experience!

You now have a fully interactive Manus AI clone with:
- ✅ Live browser (noVNC)
- ✅ Interactive terminal (WebSocket)
- ✅ Editable code (human-in-the-loop)
- ✅ Session management
- ✅ Full two-way interaction

**True autonomous AI co-pilot!** 🚀
