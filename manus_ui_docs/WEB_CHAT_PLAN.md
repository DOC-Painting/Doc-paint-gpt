# Modern Web Chat Interface for MetaGPT + OpenManus

## 🎯 Goal
Create a modern, dark-themed web chat interface with real-time WebSocket communication to interact with the MetaGPT + OpenManus integrated system.

## 🏗️ Architecture

```
┌─────────────────────┐
│   React Frontend    │
│  (Dark + Flashy)    │
│   Port: 5173        │
└──────────┬──────────┘
           │ WebSocket
           │
┌──────────▼──────────┐
│  FastAPI Backend    │
│  WebSocket Server   │
│   Port: 8765        │
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│  MetaGPT+OpenManus  │
│   MCP Integration   │
└─────────────────────┘
```

## 📦 Tech Stack

### Frontend
- **React 18** - UI framework
- **Vite** - Build tool (fast HMR)
- **TailwindCSS** - Utility-first CSS
- **Framer Motion** - Animations
- **Lucide React** - Icons
- **WebSocket API** - Real-time communication

### Backend
- **FastAPI** - Python web framework
- **WebSockets** - Real-time bidirectional communication
- **Uvicorn** - ASGI server
- **Integration** - Uses existing `communicate.py` logic

## 🎨 UI Features

### Dark Theme
- Background: `#0a0a0a` (near black)
- Cards: `#1a1a1a` (dark gray)
- Accent: `#3b82f6` (blue) / `#8b5cf6` (purple)
- Text: `#ffffff` (white) / `#a1a1aa` (gray)

### Flashy Elements
- Gradient borders on active elements
- Smooth message animations
- Typing indicators
- Pulse effects on buttons
- Glow effects on hover
- Smooth scrolling

### Layout
```
┌────────────────────────────────────┐
│  Header (MetaGPT + OpenManus)      │
├────────────────────────────────────┤
│                                    │
│  Chat Messages Area                │
│  (Scrollable)                      │
│                                    │
│  ┌──────────────────────────┐     │
│  │ User: bash ls -la        │     │
│  └──────────────────────────┘     │
│                                    │
│  ┌──────────────────────────┐     │
│  │ Assistant: [output]      │     │
│  └──────────────────────────┘     │
│                                    │
├────────────────────────────────────┤
│  Input Box + Send Button          │
└────────────────────────────────────┘
```

## 🔧 Implementation Steps

### Phase 1: Backend WebSocket Server
1. Create FastAPI app with WebSocket endpoint
2. Integrate with existing `communicate.py` logic
3. Handle message routing (bash, browser, view, create)
4. Add error handling and logging

### Phase 2: Frontend Setup
1. Create React + Vite project
2. Install dependencies (TailwindCSS, Framer Motion, etc.)
3. Setup dark theme configuration
4. Create component structure

### Phase 3: UI Components
1. **ChatMessage** - Display user/assistant messages
2. **MessageInput** - Input field with send button
3. **Header** - Title and status indicator
4. **TypingIndicator** - Animated dots
5. **ConnectionStatus** - WebSocket connection state

### Phase 4: WebSocket Integration
1. Connect to backend WebSocket
2. Send messages
3. Receive responses
4. Handle connection states (connecting, connected, disconnected)
5. Auto-reconnect on disconnect

### Phase 5: Features
1. Command history (up/down arrows)
2. Syntax highlighting for code blocks
3. Copy button for code/output
4. Clear chat button
5. Export chat history

## 📁 Project Structure

```
metagpt/
├── web_chat/
│   ├── backend/
│   │   ├── server.py          # FastAPI WebSocket server
│   │   ├── requirements.txt   # Python dependencies
│   │   └── README.md
│   │
│   └── frontend/
│       ├── src/
│       │   ├── components/
│       │   │   ├── ChatMessage.jsx
│       │   │   ├── MessageInput.jsx
│       │   │   ├── Header.jsx
│       │   │   └── TypingIndicator.jsx
│       │   ├── hooks/
│       │   │   └── useWebSocket.js
│       │   ├── App.jsx
│       │   └── main.jsx
│       ├── public/
│       ├── index.html
│       ├── package.json
│       ├── vite.config.js
│       └── tailwind.config.js
│
└── start_web_chat.sh          # Startup script
```

## 🚀 Usage

```bash
# Start the web chat interface
./start_web_chat.sh

# Or manually:
# Terminal 1: Start backend
cd web_chat/backend
python server.py

# Terminal 2: Start frontend
cd web_chat/frontend
npm run dev

# Open browser: http://localhost:5173
```

## 💬 Example Interactions

```
User: bash ls -la /home/thedoc/metagpt
Assistant: [Shows directory listing with syntax highlighting]

User: browser Go to github.com/geekan/MetaGPT and get star count
Assistant: [Shows browser automation progress and result]

User: create /tmp/test.txt Hello World
Assistant: [Confirms file creation]

User: view /tmp/test.txt
Assistant: [Shows file contents]
```

## 🎯 Next Steps

1. Create backend WebSocket server
2. Create React frontend
3. Connect them together
4. Add styling and animations
5. Test all features
6. Deploy!
