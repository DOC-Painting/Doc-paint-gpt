# OpenManus MCP Architecture

## 🎯 What is MCP Mode?

**MCP (Model Context Protocol)** is a standardized way for AI agents to access tools and services. OpenManus implements both an **MCP Server** (provides tools) and an **MCP Agent** (uses tools).

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    MetaGPT                              │
│                 (Orchestrator)                          │
└────────────────────┬────────────────────────────────────┘
                     │
                     ↓
┌─────────────────────────────────────────────────────────┐
│              OpenManus MCP Agent                        │
│         (app/agent/mcp.py - MCPAgent)                   │
│                                                          │
│  • Connects to MCP Server via stdio/SSE                 │
│  • Discovers available tools                            │
│  • Executes tool calls                                  │
│  • Manages conversation state                           │
└────────────────────┬────────────────────────────────────┘
                     │
                     ↓ (stdio or SSE transport)
┌─────────────────────────────────────────────────────────┐
│              OpenManus MCP Server                       │
│         (app/mcp/server.py - MCPServer)                 │
│                                                          │
│  Registered Tools:                                      │
│  ├─→ bash         (Bash command execution)              │
│  ├─→ browser      (BrowserUseTool - web automation)     │
│  ├─→ editor       (StrReplaceEditor - file editing)     │
│  └─→ terminate    (Terminate - end session)             │
└─────────────────────────────────────────────────────────┘
```

---

## 🔧 How MCP Server Works

### 1. Server Initialization (`app/mcp/server.py`)

```python
class MCPServer:
    def __init__(self, name: str = "openmanus"):
        self.server = FastMCP(name)  # Uses FastMCP framework
        self.tools: Dict[str, BaseTool] = {}
        
        # Register standard tools
        self.tools["bash"] = Bash()
        self.tools["browser"] = BrowserUseTool()
        self.tools["editor"] = StrReplaceEditor()
        self.tools["terminate"] = Terminate()
```

### 2. Tool Registration

Each tool is registered with:
- **Name**: Unique identifier
- **Description**: What the tool does
- **Parameters**: JSON Schema for inputs
- **Function**: Async execution method

```python
def register_tool(self, tool: BaseTool, method_name: Optional[str] = None):
    # Wraps tool in async function
    async def tool_method(**kwargs):
        result = await tool.execute(**kwargs)
        return json.dumps(result) if isinstance(result, dict) else result
    
    # Builds docstring from tool metadata
    tool_method.__doc__ = self._build_docstring(tool_function)
    
    # Registers with FastMCP server
    self.server.tool()(tool_method)
```

### 3. Communication Transport

**stdio (Standard I/O)** - Default:
- Server runs as subprocess
- Communicates via stdin/stdout
- Used by: `python -m app.mcp.server`

**SSE (Server-Sent Events)** - Optional:
- HTTP-based streaming
- Server runs on port (e.g., 8000)
- Used for remote connections

---

## 🤖 How MCP Agent Works

### 1. Agent Initialization (`app/agent/mcp.py`)

```python
class MCPAgent(ToolCallAgent):
    async def initialize(
        self,
        connection_type: str = "stdio",
        server_url: Optional[str] = None,
        command: Optional[str] = None,
        args: Optional[List[str]] = None,
    ):
        # Connect to MCP server
        if connection_type == "stdio":
            await self.mcp_clients.connect_stdio(
                command=command,  # sys.executable (python)
                args=["-m", "app.mcp.server"]  # Run server module
            )
        elif connection_type == "sse":
            await self.mcp_clients.connect_sse(server_url=server_url)
        
        # Discover available tools
        await self._refresh_tools()
```

### 2. Tool Discovery

The agent automatically discovers tools from the server:

```python
# MCPClients (app/tool/mcp.py) manages connections
class MCPClients:
    async def connect_stdio(self, command: str, args: List[str]):
        # Starts server as subprocess
        # Reads tool list from server
        # Builds tool_map: {"bash": Tool, "browser": Tool, ...}
```

### 3. Tool Execution Flow

```
User Request
    ↓
MCPAgent.run(prompt)
    ↓
LLM decides which tool to call
    ↓
MCPAgent.execute_tool(tool_name, **params)
    ↓
MCPClients.call_tool(tool_name, params)
    ↓
[stdio/SSE] → MCP Server
    ↓
Tool.execute(**params)
    ↓
Result → Agent → LLM → Response
```

---

## 🛠️ Registered Tools

### 1. **bash** - Command Execution

```python
# Execute shell commands
{
    "name": "bash",
    "description": "Execute bash commands",
    "parameters": {
        "command": "string (required) - Command to execute",
        "working_dir": "string (optional) - Working directory"
    }
}
```

**Example:**
```python
await agent.call_tool("bash", command="ls -la", working_dir="/tmp")
```

### 2. **browser** - Web Automation

```python
# Browser automation via BrowserUseTool
{
    "name": "browser",
    "description": "Automate browser interactions",
    "parameters": {
        "task": "string (required) - What to do in browser",
        "url": "string (optional) - Starting URL"
    }
}
```

**Example:**
```python
await agent.call_tool("browser", 
    task="Search for AI agents and get top 3 results",
    url="https://google.com"
)
```

### 3. **editor** - File Editing

```python
# Edit files with str_replace
{
    "name": "editor",
    "description": "Edit files using string replacement",
    "parameters": {
        "file_path": "string (required) - Path to file",
        "old_string": "string (required) - Text to replace",
        "new_string": "string (required) - Replacement text"
    }
}
```

**Example:**
```python
await agent.call_tool("editor",
    file_path="/path/to/file.py",
    old_string="old_code",
    new_string="new_code"
)
```

### 4. **terminate** - End Session

```python
# Signal task completion
{
    "name": "terminate",
    "description": "Terminate the agent session",
    "parameters": {
        "reason": "string (optional) - Reason for termination"
    }
}
```

---

## 🔄 How MetaGPT Uses MCP Mode

### Integration Flow

```python
# metagpt_openmanus_integration.py
class OpenManusAction(Action):
    async def run(self, instruction: str) -> str:
        # Import OpenManus MCP components
        from app.agent.mcp import MCPAgent
        from app.config import Config
        
        # Load config
        config = Config.from_toml("OpenManus/config/config.toml")
        
        # Create MCP agent
        agent = MCPAgent()
        
        # Initialize with stdio connection to MCP server
        await agent.initialize(
            connection_type="stdio",
            command=sys.executable,
            args=["-m", "app.mcp.server"]
        )
        
        # Execute instruction (agent will use MCP tools)
        result = await agent.run(instruction)
        
        return result
```

### Why MCP Mode for MetaGPT Integration?

1. **Standardized Interface**: MCP provides consistent tool API
2. **Tool Discovery**: Agent automatically finds available tools
3. **Type Safety**: JSON Schema validation for parameters
4. **Extensibility**: Easy to add new tools to server
5. **Isolation**: Server runs in separate process (safer)

---

## 📊 MCP vs Single Mode

### Single Mode (`main.py`)
- Direct agent instantiation
- Tools hardcoded in agent
- No server/client separation
- Simpler but less flexible

### MCP Mode (`run_mcp.py`)
- Client-server architecture
- Dynamic tool discovery
- Tools can be added/removed without agent restart
- Better for integration (like MetaGPT)

---

## 🚀 Running MCP Mode

### Standalone MCP Mode

```bash
# Start with stdio (default)
cd /home/thedoc/metagpt/OpenManus
python run_mcp.py

# Interactive mode
python run_mcp.py --interactive

# Single prompt
python run_mcp.py --prompt "Search for AI news"

# SSE mode (requires server running separately)
python run_mcp.py --connection sse --server-url http://localhost:8000/sse
```

### Via Start Script

```bash
# MCP mode (recommended for MetaGPT integration)
./start_integrated_system.sh --mode=standalone

# or explicitly
./start_integrated_system.sh --mode=mcp
```

---

## 🔍 Configuration

### MCP Config in `config.toml`

```toml
[mcp]
server_reference = "app.mcp.server"  # Python module to run as server
```

This tells the agent where to find the MCP server code.

---

## 🎯 Benefits for MetaGPT Integration

1. **Modular Tools**: Each tool is independent and testable
2. **Process Isolation**: Server crashes don't kill MetaGPT
3. **Resource Management**: Server handles browser/file cleanup
4. **Protocol Standard**: MCP is becoming industry standard
5. **Future-Proof**: Easy to add more MCP servers (filesystem, database, etc.)

---

## 🔧 Adding Custom Tools

To add a new tool to MCP server:

```python
# 1. Create tool class (app/tool/my_tool.py)
class MyTool(BaseTool):
    name = "my_tool"
    description = "Does something useful"
    
    def to_param(self):
        return {
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "properties": {
                        "input": {"type": "string", "description": "Input data"}
                    },
                    "required": ["input"]
                }
            }
        }
    
    async def execute(self, input: str):
        # Tool logic here
        return {"result": f"Processed: {input}"}

# 2. Register in server (app/mcp/server.py)
class MCPServer:
    def __init__(self, name: str = "openmanus"):
        # ... existing tools ...
        self.tools["my_tool"] = MyTool()  # Add here
```

The agent will automatically discover and use the new tool!

---

## 📚 Key Files

| File | Purpose |
|------|---------|
| `app/mcp/server.py` | MCP server implementation |
| `app/agent/mcp.py` | MCP agent (client) |
| `app/tool/mcp.py` | MCPClients connection manager |
| `run_mcp.py` | Entry point for MCP mode |
| `config/config.toml` | MCP configuration |

---

## 🎓 Summary

**MCP Mode provides:**
- ✅ Standardized tool protocol
- ✅ Dynamic tool discovery
- ✅ Client-server architecture
- ✅ 4 built-in tools (bash, browser, editor, terminate)
- ✅ stdio/SSE transport options
- ✅ Perfect for MetaGPT integration

**When to use:**
- ✅ Integrating with MetaGPT (recommended)
- ✅ Need tool extensibility
- ✅ Want process isolation
- ✅ Building multi-agent systems

**When single mode is fine:**
- Quick standalone tasks
- No integration needed
- Simpler debugging

---

**Last Updated**: October 31, 2025  
**MCP Protocol**: Model Context Protocol (industry standard)  
**Framework**: FastMCP (Python implementation)
