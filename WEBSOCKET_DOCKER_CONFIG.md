# WebSocket & Docker Configuration Guide

## 🔌 WebSocket Connections (React UI ↔ Backend API)

### Architecture Overview

```
React UI (Port 5173)
    ↓ HTTP/SSE
FastAPI Backend (Port 8000)
    ├─ /api/agent-stream (SSE) - Agent thoughts, files, plan updates
    └─ /api/terminal-ws (WebSocket) - Shared interactive terminal
           ↓ Docker API
    Docker Container (ubuntu:latest)
        └─ Interactive bash shell at /app
```

### WebSocket Configuration

#### Backend: `/api/terminal-ws` Endpoint

Located in: `/home/thedoc/metagpt/OpenManus/app/api_server.py`

```python
# Line 786-839
@app.websocket("/api/terminal-ws")
async def terminal_websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for the SHARED interactive terminal.
    Spawns a Docker container with /bin/bash for bidirectional shell access.
    """
    global global_terminal_socket, global_terminal_container
    
    await websocket.accept()
    global_terminal_socket = websocket
    
    client = docker.from_env()
    container = client.containers.run(
        "ubuntu:latest",           # Docker image from config.toml
        command="/bin/bash",
        stdin_open=True,
        tty=True,
        detach=True
    )
    global_terminal_container = container
    
    # Bidirectional streaming between WebSocket and Docker container
```

**Features:**
- ✅ Single shared terminal per session
- ✅ Full TTY support (colors, cursor movement, etc.)
- ✅ Agent and user share the same terminal
- ✅ Commands executed by agent visible to user
- ✅ User can type commands while agent is running

#### Frontend: TerminalTab.jsx Connection

Located in: `/home/thedoc/metagpt/manus_ui_frontend/src/components/TerminalTab.jsx`

```javascript
// Line 53
const ws = new WebSocket('ws://localhost:8000/api/terminal-ws');

ws.onopen = () => {
  console.log('Terminal WebSocket connected');
  term.write('Connected to shared terminal...\r\n');
};

ws.onmessage = (event) => {
  term.write(event.data);  // Write Docker output to xterm.js
};

// Send user keyboard input to Docker container
term.onData((data) => {
  if (ws.readyState === WebSocket.OPEN) {
    ws.send(data);
  }
});
```

**Features:**
- ✅ xterm.js terminal emulator
- ✅ Automatic reconnection on page reload
- ✅ Proper cleanup on component unmount
- ✅ Fit addon for responsive sizing

---

## 🐳 Docker Sandbox Configuration

### Configuration File

Located in: `/home/thedoc/metagpt/OpenManus/config/config.toml`

```toml
[sandbox]
use_sandbox = true              # Docker sandbox enabled
image = "ubuntu:latest"         # Terminal container image  
work_dir = "/app"               # Working directory
memory_limit = "1g"             # RAM limit
cpu_limit = 2.0                 # CPU cores
timeout = 300                   # 5 minute timeout
network_enabled = true          # Internet access
```

### Docker Images Used

| Purpose | Image | Container Lifecycle |
|---------|-------|-------------------|
| **Terminal** | `ubuntu:latest` | Created on WebSocket connect, destroyed on disconnect |
| **Agent Build** | Same container | Agent executes commands in shared terminal |

**Why ubuntu:latest?**
- Lightweight (~77MB compressed)
- Standard GNU/Linux tools pre-installed
- Compatible with most build commands
- Fast startup time

### How Agent Uses Docker

Located in: `/home/thedoc/metagpt/OpenManus/app/api_server.py`

```python
# Line 79-124: run_in_shared_terminal()
async def run_in_shared_terminal(command: str):
    """
    Executes a command in the globally shared terminal container
    and pipes its output to the global WebSocket.
    """
    global global_terminal_socket, global_terminal_container
    
    # 1. Echo command to user's terminal
    await global_terminal_socket.send_text(f"$ {command}\r\n")
    
    # 2. Execute in Docker container
    exec_result = global_terminal_container.exec_run(
        cmd=f"/bin/bash -c \"{command}\"",
        stdout=True,
        stderr=True,
        stream=True,
        workdir="/app"
    )
    
    # 3. Stream output to WebSocket (visible to user)
    for chunk in exec_result.output:
        if chunk:
            await global_terminal_socket.send_text(chunk.decode('utf-8'))
```

**Example Agent Command Flow:**
```
Agent: "Create package.json"
  → Calls run_in_shared_terminal("echo '{...}' > package.json")
  → User sees: $ echo '{...}' > package.json
  → User sees: (file created)
  
Agent: "Install dependencies"  
  → Calls run_in_shared_terminal("npm install")
  → User sees: $ npm install
  → User sees: npm install output streaming live
```

### File Writing to Container

Located in: `/home/thedoc/metagpt/OpenManus/app/api_server.py`

```python
# Line 126-154: write_file_to_container()
async def write_file_to_container(file_path: str, content: str):
    """Writes a file to the shared Docker container."""
    global global_terminal_container
    
    full_path = f"/app/{file_path}"
    
    # Create in-memory tarball
    tar_stream = io.BytesIO()
    with tarfile.open(fileobj=tar_stream, mode='w') as tar:
        file_data = content.encode('utf-8')
        tarinfo = tarfile.TarInfo(name=full_path)
        tarinfo.size = len(file_data)
        tar.addfile(tarinfo, io.BytesIO(file_data))
    
    tar_stream.seek(0)
    
    # Use Docker API to write file
    global_terminal_container.put_archive(path='/', data=tar_stream)
```

**Why use tarball instead of docker exec?**
- More reliable for binary files
- Preserves file permissions
- Atomic write operation
- Handles large files better

---

## 🔧 Configuration Checklist

### Backend Prerequisites

- [x] Docker daemon running (`docker ps` works)
- [x] Python package `docker~=7.1.0` installed
- [x] FastAPI backend can bind to port 8000
- [x] `config.toml` has `use_sandbox = true`
- [x] Ubuntu image pulled: `docker pull ubuntu:latest`

### Frontend Prerequisites

- [x] React dev server on port 5173
- [x] WebSocket connection to `ws://localhost:8000/api/terminal-ws`
- [x] xterm.js and xterm-addon-fit installed
- [x] CORS enabled on backend for http://localhost:5173

### Network Configuration

**Development (Current Setup):**
```
Frontend:  http://localhost:5173
Backend:   http://localhost:8000
WebSocket: ws://localhost:8000/api/terminal-ws
```

**Production (Future):**
```
Frontend:  https://yourdomain.com
Backend:   https://yourdomain.com/api
WebSocket: wss://yourdomain.com/api/terminal-ws
```

Update WebSocket URL in `TerminalTab.jsx`:
```javascript
// Development
const ws = new WebSocket('ws://localhost:8000/api/terminal-ws');

// Production
const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
const wsHost = window.location.host;
const ws = new WebSocket(`${wsProtocol}//${wsHost}/api/terminal-ws`);
```

---

## 🐛 Troubleshooting

### WebSocket Connection Fails

**Symptom:** "WebSocket connection error" in terminal

**Check:**
```bash
# 1. Is backend running?
curl http://localhost:8000/health

# 2. Is Docker daemon running?
docker ps

# 3. Check backend logs
tail -f logs/api_server.log

# 4. Check browser console
# Open DevTools > Console > Look for WebSocket errors
```

**Common Causes:**
- Backend not started (`./start_manus_ui.sh`)
- Docker daemon not running (`sudo systemctl start docker`)
- Port 8000 already in use (`lsof -ti:8000`)
- Firewall blocking WebSocket
- CORS misconfiguration

### Docker Container Fails to Start

**Symptom:** Terminal shows "Terminal is not connected"

**Check:**
```bash
# 1. Can Docker API be accessed?
python3 -c "import docker; print(docker.from_env().ping())"

# 2. Is ubuntu:latest available?
docker images | grep ubuntu

# 3. Pull ubuntu if missing
docker pull ubuntu:latest

# 4. Check Docker daemon logs
sudo journalctl -u docker -n 50
```

### Terminal Not Responding

**Symptom:** Can't type in terminal, commands don't execute

**Check:**
```javascript
// In browser DevTools console:
// 1. Check WebSocket state
console.log(wsRef.current?.readyState);
// 0 = CONNECTING, 1 = OPEN, 2 = CLOSING, 3 = CLOSED

// 2. Try reconnecting
window.location.reload();
```

### Agent Commands Not Visible in Terminal

**Symptom:** Agent runs but terminal is blank

**Cause:** `global_terminal_socket` is None

**Fix:** Refresh browser to create new WebSocket connection

---

## 📊 Architecture Benefits

### Why Shared Terminal?

**Benefits:**
- ✅ **Transparency:** User sees exactly what agent is doing
- ✅ **Control:** User can interrupt or modify commands
- ✅ **Debugging:** Easy to see where build fails
- ✅ **Learning:** User learns by watching agent work

**Alternative (Not Used):**
- Separate terminal for agent commands
- User can't see agent's terminal
- Harder to debug issues
- Less transparency

### Why Docker Sandbox?

**Benefits:**
- ✅ **Isolation:** Agent can't damage host system
- ✅ **Reproducibility:** Clean environment every time
- ✅ **Cleanup:** Container destroyed after session
- ✅ **Security:** Limited resource access

**vs. Daytona:**
- Daytona: Cloud-based, more complex setup
- Docker: Local, simple, fast
- **Decision:** Docker for development, Daytona optional for production

---

## 🚀 Testing WebSocket Connection

### Manual Test

```bash
# Terminal 1: Start backend
cd /home/thedoc/metagpt
./start_manus_ui.sh

# Terminal 2: Test WebSocket with wscat
npm install -g wscat
wscat -c ws://localhost:8000/api/terminal-ws

# You should see:
# Connected to shared terminal...
# Type commands and see them execute in Docker container
```

### Browser DevTools Test

```javascript
// Open browser console at http://localhost:5173
const ws = new WebSocket('ws://localhost:8000/api/terminal-ws');

ws.onopen = () => console.log('✅ Connected');
ws.onmessage = (e) => console.log('📩 Received:', e.data);
ws.onerror = (e) => console.error('❌ Error:', e);

// Send test command
ws.send('echo "Hello from WebSocket"\n');

// Should see Docker output in console
```

---

## 📝 Summary

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Frontend Terminal** | xterm.js | Terminal emulator in browser |
| **WebSocket** | FastAPI | Real-time bidirectional communication |
| **Backend Executor** | Docker Python SDK | Execute commands in container |
| **Sandbox** | Docker (ubuntu:latest) | Isolated execution environment |
| **File Writer** | tarfile + Docker API | Write generated files to container |

**Data Flow:**
```
User types in browser terminal
  → WebSocket sends to FastAPI
  → FastAPI sends to Docker stdin
  → Docker executes command
  → Docker stdout → FastAPI → WebSocket
  → Browser terminal displays output
```

**Agent Flow:**
```
Agent generates code
  → write_file_to_container() via tarball
  → run_in_shared_terminal() for npm/pip/etc
  → Output streams to user's terminal
  → User sees everything in real-time
```

This architecture provides **maximum transparency and control** while maintaining **security through Docker isolation**.
