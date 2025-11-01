# Manus-Style UI Build Guide

## ✅ Current Status

### Backend Complete
- ✅ OpenManus Web API created (`/OpenManus/app/api_server.py`)
- ✅ SSE streaming endpoints ready
- ✅ Two-stage architecture (MetaGPT Design → OpenManus Build)
- ✅ Timeout issue fixed in LLM initialization

### System Ready
- ✅ Neo4j running (port 7475)
- ✅ Redis running (port 6379)
- ✅ Ollama with qwen3-vl:4b
- ✅ MCP tools working (bash, browser, editor, terminate)
- ✅ Browser configured for live viewing (headless=false)

## 🎨 Frontend Architecture (From Screenshots)

### 3-Panel Layout
```
┌────────────────────────────────────────────────────────────┐
│  [Sidebar]  │  [Chat + LivePlan]  │  [Computer View]      │
│             │                      │                        │
│  - New Task │  User: "Build..."   │  Tabs:                │
│  - History  │                      │  - Editor (Monaco)    │
│  - Settings │  Manus is working:  │  - Terminal (xterm)   │
│             │  ☑ Find header      │  - Browser (noVNC)    │
│             │  ⏳ Read file       │                        │
│             │  ○ Edit file        │  [Live code display]  │
└────────────────────────────────────────────────────────────┘
```

### Tech Stack (Exact Match to Manus)
```json
{
  "framework": "React 18 + Vite",
  "layout": "react-resizable-panels",
  "styling": "Tailwind CSS (dark theme)",
  "icons": "Lucide React",
  "editor": "@monaco-editor/react",
  "terminal": "xterm + xterm-addon-fit",
  "streaming": "EventSource (SSE)",
  "state": "React hooks (useState, useEffect)"
}
```

## 📦 Frontend Setup Commands

```bash
# Create React project
cd /home/thedoc/metagpt
npm create vite@latest manus_ui_frontend -- --template react
cd manus_ui_frontend

# Install dependencies
npm install

# Install UI libraries
npm install react-resizable-panels
npm install @monaco-editor/react
npm install xterm xterm-addon-fit
npm install lucide-react

# Install Tailwind
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
```

## 🏗️ Component Structure

```
src/
├── App.jsx                      # Main app with 3-panel layout
├── components/
│   ├── Sidebar.jsx             # Left panel (New Task, History)
│   ├── ChatView.jsx            # Center panel
│   │   ├── MessageList.jsx     # Chat messages
│   │   ├── LivePlan.jsx        # "Manus is working" component
│   │   └── PromptInput.jsx     # Input box
│   └── ComputerView.jsx        # Right panel
│       ├── EditorTab.jsx       # Monaco editor
│       ├── TerminalTab.jsx     # xterm terminal
│       └── BrowserTab.jsx      # Browser view
├── hooks/
│   └── useAgentStream.js       # SSE connection hook
└── styles/
    └── index.css               # Tailwind config
```

## 🎯 Key Components Implementation

### 1. Main App Layout (react-resizable-panels)

```jsx
// App.jsx
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels';
import Sidebar from './components/Sidebar';
import ChatView from './components/ChatView';
import ComputerView from './components/ComputerView';

export default function App() {
  return (
    <div className="h-screen bg-slate-900">
      <PanelGroup direction="horizontal">
        {/* Left: Sidebar */}
        <Panel defaultSize={20} minSize={15}>
          <Sidebar />
        </Panel>
        
        <PanelResizeHandle className="w-1 bg-slate-700 hover:bg-slate-600" />
        
        {/* Center + Right: Nested panels */}
        <Panel defaultSize={80}>
          <PanelGroup direction="horizontal">
            {/* Center: Chat */}
            <Panel defaultSize={50} minSize={30}>
              <ChatView />
            </Panel>
            
            <PanelResizeHandle className="w-1 bg-slate-700 hover:bg-slate-600" />
            
            {/* Right: Computer */}
            <Panel defaultSize={50} minSize={30}>
              <ComputerView />
            </Panel>
          </PanelGroup>
        </Panel>
      </PanelGroup>
    </div>
  );
}
```

### 2. LivePlan Component (SSE Updates)

```jsx
// components/LivePlan.jsx
import { CheckCircle2, Circle, Loader2 } from 'lucide-react';

export default function LivePlan({ steps }) {
  return (
    <div className="bg-slate-800 rounded-lg p-4 my-4">
      <div className="flex items-center gap-2 mb-3">
        <Loader2 className="w-4 h-4 animate-spin text-blue-400" />
        <span className="text-white font-semibold">Manus is working</span>
      </div>
      
      <div className="space-y-2">
        {steps.map((step, idx) => (
          <div key={idx} className="flex items-center gap-2 text-sm">
            {step.status === 'completed' && (
              <CheckCircle2 className="w-4 h-4 text-green-400" />
            )}
            {step.status === 'in_progress' && (
              <Loader2 className="w-4 h-4 animate-spin text-blue-400" />
            )}
            {step.status === 'pending' && (
              <Circle className="w-4 h-4 text-slate-500" />
            )}
            <span className={
              step.status === 'completed' ? 'text-slate-400 line-through' :
              step.status === 'in_progress' ? 'text-white' :
              'text-slate-500'
            }>
              {step.text}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
```

### 3. Monaco Editor Component

```jsx
// components/EditorTab.jsx
import Editor from '@monaco-editor/react';

export default function EditorTab({ filename, content }) {
  return (
    <div className="h-full flex flex-col bg-slate-900">
      {/* Tab header */}
      <div className="bg-slate-800 px-4 py-2 border-b border-slate-700">
        <span className="text-sm text-slate-300">
          Manus is using <span className="text-white font-semibold">Editor</span>
        </span>
      </div>
      
      {/* File name */}
      <div className="bg-slate-850 px-4 py-1 text-xs text-slate-400">
        {filename}
      </div>
      
      {/* Editor */}
      <div className="flex-1">
        <Editor
          height="100%"
          defaultLanguage="typescript"
          theme="vs-dark"
          value={content}
          options={{
            readOnly: true,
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

### 4. SSE Hook

```jsx
// hooks/useAgentStream.js
import { useState, useEffect } from 'react';

export function useAgentStream(prompt) {
  const [messages, setMessages] = useState([]);
  const [planSteps, setPlanSteps] = useState([]);
  const [currentFile, setCurrentFile] = useState(null);
  const [phase, setPhase] = useState('idle'); // 'design' | 'build' | 'done'
  
  useEffect(() => {
    if (!prompt) return;
    
    const evtSource = new EventSource(
      `http://localhost:8000/api/agent-stream?prompt=${encodeURIComponent(prompt)}`
    );
    
    evtSource.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      switch (data.type) {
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
          
        case 'file_created':
          setCurrentFile({
            filename: data.filename,
            content: data.content
          });
          break;
          
        case 'done':
          setPhase('done');
          evtSource.close();
          break;
      }
    };
    
    evtSource.onerror = () => {
      evtSource.close();
    };
    
    return () => evtSource.close();
  }, [prompt]);
  
  return { messages, planSteps, currentFile, phase };
}
```

## 🚀 Next Steps

1. **Create the frontend project**:
   ```bash
   cd /home/thedoc/metagpt
   npm create vite@latest manus_ui_frontend -- --template react
   ```

2. **Install dependencies** (see commands above)

3. **Copy component code** from this guide

4. **Configure Tailwind** for dark theme

5. **Start both servers**:
   ```bash
   # Terminal 1: Backend
   cd /home/thedoc/metagpt/OpenManus
   python -m app.api_server
   
   # Terminal 2: Frontend
   cd /home/thedoc/metagpt/manus_ui_frontend
   npm run dev
   ```

6. **Test the flow**:
   - Open http://localhost:5173
   - Type: "Build a simple website"
   - Watch MetaGPT design (left panel)
   - See ARD appear (center panel)
   - Watch OpenManus build (right panel with Monaco editor)

## 📚 Resources

- Backend: `/home/thedoc/metagpt/OpenManus/app/api_server.py`
- Screenshots: Reference images show exact layout
- Manus UI: Dark theme, 3-panel, resizable

Ready to build! 🚀
