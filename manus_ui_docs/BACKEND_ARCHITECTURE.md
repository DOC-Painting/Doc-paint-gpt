# OpenManus Backend & Communication Architecture

## 🏗️ Backend Technology Stack

### Core Communication: **MCP (Model Context Protocol)**

OpenManus uses the **official MCP Python SDK** for client-server communication:

```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.sse import sse_client
from mcp.client.stdio import stdio_client
from mcp.types import ListToolsResult, TextContent
```

---

## 🔌 Communication Protocols

### 1. **stdio (Standard I/O)** - Default & Recommended

**How it works:**
```
MetaGPT/Agent
    ↓
MCPClients.connect_stdio()
    ↓
Spawns subprocess: python -m app.mcp.server
    ↓
stdin/stdout pipes for communication
    ↓
JSON-RPC messages over stdio
    ↓
MCP Server executes tools
    ↓
Results back via stdout
```

**Implementation:**
```python
# app/tool/mcp.py
async def connect_stdio(self, command: str, args: List[str]):
    server_params = StdioServerParameters(command=command, args=args)
    stdio_transport = await exit_stack.enter_async_context(
        stdio_client(server_params)
    )
    read, write = stdio_transport
    session = await exit_stack.enter_async_context(ClientSession(read, write))
```

**Advantages:**
- ✅ No network overhead
- ✅ Process isolation
- ✅ Secure (no exposed ports)
- ✅ Fast (local pipes)
- ✅ Automatic cleanup on exit

### 2. **SSE (Server-Sent Events)** - HTTP Streaming

**How it works:**
```
Agent
    ↓
MCPClients.connect_sse(url="http://localhost:8000/sse")
    ↓
HTTP connection to MCP server
    ↓
Server-Sent Events for streaming
    ↓
Bidirectional JSON-RPC over HTTP
```

**Implementation:**
```python
async def connect_sse(self, server_url: str):
    streams_context = sse_client(url=server_url)
    streams = await exit_stack.enter_async_context(streams_context)
    session = await exit_stack.enter_async_context(ClientSession(*streams))
```

**Advantages:**
- ✅ Remote connections possible
- ✅ HTTP-based (firewall friendly)
- ✅ Streaming responses
- ✅ Can run server separately

**Use cases:**
- Remote MCP servers
- Distributed systems
- Web-based interfaces

---

## 📡 Message Protocol: JSON-RPC 2.0

All communication uses **JSON-RPC 2.0** over the transport layer:

### Tool Call Example

**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "bash",
    "arguments": {
      "command": "ls -la"
    }
  }
}
```

**Response:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "total 48\ndrwxr-xr-x  12 user  staff   384 Oct 31 06:00 .\n..."
      }
    ]
  }
}
```

### Tool Discovery

**Request:**
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/list",
  "params": {}
}
```

**Response:**
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "tools": [
      {
        "name": "bash",
        "description": "Execute bash commands",
        "inputSchema": {
          "type": "object",
          "properties": {
            "command": {"type": "string"}
          },
          "required": ["command"]
        }
      },
      {
        "name": "browser",
        "description": "Browser automation",
        "inputSchema": {...}
      }
    ]
  }
}
```

---

## 🖥️ User Interfaces

### Current Interfaces

#### 1. **Terminal/CLI** (Default)

**Entry points:**
- `python main.py` - Single agent mode
- `python run_mcp.py` - MCP mode
- `python run_mcp.py --interactive` - Interactive CLI

**Interface:**
```bash
$ python run_mcp.py --interactive

MCP Agent Interactive Mode (type 'exit' to quit)

Enter your request: Search for AI news and summarize top 3 results

Agent: [Executes browser tool, searches, returns summary]

Enter your request: Create a Python file with hello world

Agent: [Uses str_replace_editor to create file]
```

**Pros:**
- ✅ Simple and fast
- ✅ No dependencies
- ✅ Scriptable
- ✅ Works over SSH

**Cons:**
- ❌ No rich formatting
- ❌ No image display
- ❌ Text-only output

#### 2. **A2A Protocol Server** (Agent-to-Agent)

**Entry point:**
- `protocol/a2a/app/main.py`

**Technology:**
- **Starlette** (ASGI framework)
- **A2A Protocol** (Agent-to-Agent communication)
- **HTTP/REST API**

**Purpose:**
- Agent-to-agent communication
- Programmatic access
- Integration with other systems

**Not a user interface** - It's an API for other agents/systems to interact with OpenManus.

---

## 🎨 No Built-in Modern Chat UI

**OpenManus does NOT include:**
- ❌ Web-based chat interface
- ❌ Gradio UI
- ❌ Streamlit dashboard
- ❌ React/Vue frontend
- ❌ GUI application

**Why?**
- Designed as a **backend agent framework**
- Meant to be integrated into other systems (like MetaGPT)
- Focus on agent capabilities, not UI

---

## 💡 Adding a Modern Chat Interface

### Option 1: Build Custom Web UI

**Technology Stack:**
```
Frontend: React/Vue/Svelte
    ↓
WebSocket/SSE connection
    ↓
FastAPI Backend (new)
    ↓
OpenManus MCP Agent
```

**Implementation:**

```python
# custom_web_interface.py
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
import asyncio

app = FastAPI()

# Serve simple HTML chat interface
@app.get("/")
async def get():
    return HTMLResponse("""
    <!DOCTYPE html>
    <html>
    <head><title>OpenManus Chat</title></head>
    <body>
        <div id="chat"></div>
        <input id="input" type="text" />
        <button onclick="send()">Send</button>
        <script>
            const ws = new WebSocket('ws://localhost:8000/ws');
            ws.onmessage = (e) => {
                document.getElementById('chat').innerHTML += 
                    '<div>' + e.data + '</div>';
            };
            function send() {
                const input = document.getElementById('input');
                ws.send(input.value);
                input.value = '';
            }
        </script>
    </body>
    </html>
    """)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    # Initialize OpenManus agent
    from app.agent.mcp import MCPAgent
    agent = MCPAgent()
    await agent.initialize(
        connection_type="stdio",
        command="python",
        args=["-m", "app.mcp.server"]
    )
    
    while True:
        # Receive message from browser
        message = await websocket.receive_text()
        
        # Send to OpenManus
        result = await agent.run(message)
        
        # Send result back to browser
        await websocket.send_text(result)
```

### Option 2: Use Gradio (Quick & Easy)

```python
# gradio_interface.py
import gradio as gr
import asyncio
from app.agent.mcp import MCPAgent

# Initialize agent
agent = None

async def init_agent():
    global agent
    agent = MCPAgent()
    await agent.initialize(
        connection_type="stdio",
        command="python",
        args=["-m", "app.mcp.server"]
    )

async def chat(message, history):
    if agent is None:
        await init_agent()
    
    result = await agent.run(message)
    return result

# Create Gradio interface
demo = gr.ChatInterface(
    fn=chat,
    title="OpenManus Chat",
    description="Chat with OpenManus AI Agent",
    theme="soft",
    examples=[
        "Search for AI news",
        "Create a Python hello world file",
        "List files in current directory"
    ]
)

if __name__ == "__main__":
    asyncio.run(init_agent())
    demo.launch(server_name="0.0.0.0", server_port=7860)
```

**Install:**
```bash
pip install gradio
python gradio_interface.py
```

**Access:** http://localhost:7860

### Option 3: Use Streamlit

```python
# streamlit_interface.py
import streamlit as st
import asyncio
from app.agent.mcp import MCPAgent

st.title("🤖 OpenManus Chat")

# Initialize agent in session state
if 'agent' not in st.session_state:
    async def init():
        agent = MCPAgent()
        await agent.initialize(
            connection_type="stdio",
            command="python",
            args=["-m", "app.mcp.server"]
        )
        return agent
    
    st.session_state.agent = asyncio.run(init())

# Chat interface
if 'messages' not in st.session_state:
    st.session_state.messages = []

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("What would you like me to do?"):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Get agent response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result = asyncio.run(st.session_state.agent.run(prompt))
            st.markdown(result)
    
    st.session_state.messages.append({"role": "assistant", "content": result})
```

**Install:**
```bash
pip install streamlit
streamlit run streamlit_interface.py
```

**Access:** http://localhost:8501

---

## 🔄 How MetaGPT Integrates

### Current Integration (No UI)

```python
# metagpt_openmanus_integration.py
class OpenManusAction(Action):
    async def run(self, instruction: str) -> str:
        # MetaGPT calls OpenManus programmatically
        agent = MCPAgent()
        await agent.initialize(connection_type="stdio", ...)
        result = await agent.run(instruction)
        return result
```

**Flow:**
```
MetaGPT (orchestrator)
    ↓ Python function call
OpenManus Agent
    ↓ stdio (JSON-RPC)
MCP Server
    ↓ Tool execution
Results back to MetaGPT
```

**No UI needed** - MetaGPT handles the orchestration and can have its own UI.

---

## 📊 Architecture Summary

```
┌─────────────────────────────────────────────────────┐
│              User Interface Layer                    │
│  (Terminal CLI / Custom Web UI / Gradio / etc.)     │
└────────────────────┬────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────┐
│              Agent Layer                             │
│         MCPAgent (app/agent/mcp.py)                 │
│  • Manages conversation state                        │
│  • Calls LLM for decisions                          │
│  • Executes tool calls                              │
└────────────────────┬────────────────────────────────┘
                     │
                     │ stdio/SSE (JSON-RPC 2.0)
                     │
┌────────────────────▼────────────────────────────────┐
│           MCP Communication Layer                    │
│         MCPClients (app/tool/mcp.py)                │
│  • ClientSession management                          │
│  • stdio_client / sse_client                        │
│  • Tool discovery & execution                        │
└────────────────────┬────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────┐
│              MCP Server Layer                        │
│         MCPServer (app/mcp/server.py)               │
│  • FastMCP framework                                 │
│  • Tool registration                                 │
│  • Request handling                                  │
└────────────────────┬────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────┐
│              Tool Layer                              │
│  • bash (Bash)                                       │
│  • browser (BrowserUseTool)                         │
│  • editor (StrReplaceEditor)                        │
│  • terminate (Terminate)                            │
└─────────────────────────────────────────────────────┘
```

---

## 🎯 Key Takeaways

### Backend
- ✅ **MCP Protocol** - Industry standard for AI agents
- ✅ **JSON-RPC 2.0** - Structured message format
- ✅ **stdio/SSE** - Flexible transport options
- ✅ **FastMCP** - Python framework for MCP servers
- ✅ **Async/await** - Modern Python async architecture

### Communication
- ✅ **Process isolation** - Server runs as subprocess
- ✅ **Bidirectional** - Agent can call tools, tools can respond
- ✅ **Streaming** - SSE supports real-time updates
- ✅ **Type-safe** - JSON Schema for tool parameters

### UI Status
- ❌ **No built-in modern chat UI**
- ✅ **Terminal CLI** available
- ✅ **A2A API** for agent-to-agent
- ✅ **Easy to add** Gradio/Streamlit/custom UI

### For MetaGPT Integration
- ✅ **Programmatic API** - No UI needed
- ✅ **stdio transport** - Fast and secure
- ✅ **MetaGPT orchestrates** - Can have its own UI
- ✅ **Clean separation** - Backend logic independent of UI

---

## 🚀 Recommendation

**For your MetaGPT + OpenManus setup:**

1. **Keep current architecture** - stdio communication is perfect
2. **Add Gradio UI** (optional) - If you want a chat interface
3. **Let MetaGPT orchestrate** - It's designed for this
4. **Build custom UI later** - If needed for specific use cases

**Quick Gradio Setup:**
```bash
cd /home/thedoc/metagpt/OpenManus
pip install gradio
# Create gradio_interface.py (code above)
python gradio_interface.py
```

---

**Last Updated**: October 31, 2025  
**Backend**: MCP Protocol (stdio/SSE)  
**Message Format**: JSON-RPC 2.0  
**UI**: Terminal CLI (Gradio/Streamlit can be added)
