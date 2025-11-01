# MetaGPT ↔ OpenManus Connection Architecture

## 🔗 How They Connect

### **Connection Type: Direct Python Import**

MetaGPT connects to OpenManus through **direct Python module imports** - no network, no RPC, just function calls!

```python
# metagpt_openmanus_integration.py

# 1. Add OpenManus to Python path
sys.path.insert(0, "/home/thedoc/metagpt/OpenManus")

# 2. Import OpenManus components
from app.agent import Agent
from app.config import Config

# 3. Create and use agent
agent = Agent(config=config)
result = await agent.run(instruction)
```

**No HTTP, no JSON-RPC between MetaGPT and OpenManus!**

---

## 🏗️ Complete Connection Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        MetaGPT                              │
│                    (Orchestrator)                           │
│                                                             │
│  ┌──────────────────────────────────────────────┐          │
│  │  MetaGPT Roles (PM, Architect, Engineer)     │          │
│  │                                               │          │
│  │  One role: WebAutomationRole                 │          │
│  │    ↓                                          │          │
│  │  Actions:                                     │          │
│  │    • OpenManusAction                          │          │
│  │    • BrowserAutomationAction                 │          │
│  │    • WebSearchAction                          │          │
│  │    • DataExtractionAction                    │          │
│  └──────────────────┬───────────────────────────┘          │
│                     │                                       │
│                     │ Python function call                  │
│                     │ (no network!)                         │
└─────────────────────┼───────────────────────────────────────┘
                      │
                      ↓ Direct import
┌─────────────────────▼───────────────────────────────────────┐
│              OpenManus Agent                                │
│         (app.agent.Agent)                                   │
│                                                             │
│  • Receives instruction from MetaGPT                        │
│  • Manages conversation state                               │
│  • Calls LLM for decisions                                  │
└─────────────┬──────────────────────┬────────────────────────┘
              │                      │
              ↓ REST API             ↓ JSON-RPC 2.0
              │ (HTTPS)              │ (stdio)
              │                      │
┌─────────────▼──────────┐  ┌────────▼──────────────────────┐
│   DeepSeek LLM         │  │   OpenManus MCP Server        │
│   (Cloud API)          │  │   (Local subprocess)          │
│                        │  │                               │
│  • Reasoning           │  │  • bash tool                  │
│  • Tool selection      │  │  • browser tool               │
│  • Response generation │  │  • editor tool                │
└────────────────────────┘  │  • terminate tool             │
                            └───────────────────────────────┘
```

---

## 🔌 Connection Layers Breakdown

### **Layer 1: MetaGPT → OpenManus (Python)**

**Protocol:** Direct Python function calls
**Transport:** In-process (same Python interpreter)
**Format:** Python objects

```python
# In MetaGPT code
class OpenManusAction(Action):
    async def run(self, instruction: str) -> str:
        # Direct import - no network!
        from app.agent import Agent
        from app.config import Config
        
        # Create agent instance
        agent = Agent(config=config)
        
        # Call agent method directly
        result = await agent.run(instruction)  # ← Direct function call
        
        return result
```

**Flow:**
```
MetaGPT Action.run()
    ↓ (Python function call)
OpenManus Agent.run()
    ↓ (returns string)
MetaGPT receives result
```

---

### **Layer 2: OpenManus → DeepSeek (REST API)**

**Protocol:** REST API (OpenAI-compatible)
**Transport:** HTTPS
**Format:** JSON

```python
# Inside OpenManus Agent
from openai import AsyncOpenAI

client = AsyncOpenAI(
    base_url="https://api.deepseek.com/v1",
    api_key="sk-..."
)

# HTTP POST request
response = await client.chat.completions.create(
    model="deepseek-reasoner",
    messages=[{"role": "user", "content": instruction}]
)
```

**Flow:**
```
OpenManus Agent
    ↓ (HTTPS POST)
DeepSeek API
    ↓ (JSON response)
OpenManus Agent
```

---

### **Layer 3: OpenManus → MCP Server (JSON-RPC)**

**Protocol:** JSON-RPC 2.0
**Transport:** stdio (stdin/stdout pipes)
**Format:** JSON-RPC messages

```python
# Inside OpenManus Agent
from mcp import ClientSession
from mcp.client.stdio import stdio_client

# Spawn subprocess
server_params = StdioServerParameters(
    command="python",
    args=["-m", "app.mcp.server"]
)

# Connect via stdio
stdio_transport = await stdio_client(server_params)
session = ClientSession(read, write)

# JSON-RPC call
result = await session.call_tool("bash", {"command": "ls"})
```

**Flow:**
```
OpenManus Agent
    ↓ (JSON-RPC over stdio)
MCP Server subprocess
    ↓ (executes tool)
    ↓ (JSON-RPC response)
OpenManus Agent
```

---

## 📊 Data Flow Example

### **User Request: "Search for AI news"**

```
1. MetaGPT receives task
   ↓
2. MetaGPT assigns to WebAutomationRole
   ↓
3. WebAutomationRole calls OpenManusAction.run("Search for AI news")
   ↓ [Python function call - in same process]
   ↓
4. OpenManusAction imports and creates OpenManus Agent
   ↓
5. OpenManus Agent calls DeepSeek LLM
   ↓ [HTTPS POST to api.deepseek.com]
   ↓
6. DeepSeek decides: "Use browser tool to search"
   ↓
7. OpenManus Agent calls MCP Server
   ↓ [JSON-RPC over stdio to subprocess]
   ↓
8. MCP Server executes browser tool
   ↓ [Opens browser, searches, extracts results]
   ↓
9. Results return via JSON-RPC
   ↓
10. OpenManus Agent sends results to DeepSeek
    ↓ [HTTPS POST]
    ↓
11. DeepSeek generates summary
    ↓
12. Summary returns to OpenManus Agent
    ↓
13. OpenManus Agent returns string to MetaGPT
    ↓ [Python return value]
    ↓
14. MetaGPT receives result and continues
```

---

## 🎯 Key Connection Points

### **1. File System Path**

```python
# metagpt_openmanus_integration.py
openmanus_path = Path(__file__).parent / "OpenManus"
# Resolves to: /home/thedoc/metagpt/OpenManus

sys.path.insert(0, str(openmanus_path))
# Now can import: from app.agent import Agent
```

### **2. Configuration**

```python
# Load OpenManus config
config_path = openmanus_path / "config" / "config.toml"
config = Config.from_toml(str(config_path))
# Uses: /home/thedoc/metagpt/OpenManus/config/config.toml
```

### **3. Shared Environment**

Both run in same conda environment:
- Same Python interpreter
- Shared dependencies
- Same Neo4j/Redis/Ollama access

---

## 🔧 Integration Methods

### **Method 1: Direct Action (Simple)**

```python
from metagpt_openmanus_integration import use_openmanus

# Direct call from any MetaGPT code
result = await use_openmanus("Search for AI agents")
```

### **Method 2: MetaGPT Action (Structured)**

```python
from metagpt_openmanus_integration import OpenManusAction

class MyRole(Role):
    def __init__(self):
        super().__init__()
        self.set_actions([OpenManusAction])
```

### **Method 3: Specialized Actions (Focused)**

```python
from metagpt_openmanus_integration import (
    BrowserAutomationAction,
    WebSearchAction,
    DataExtractionAction
)

class WebExpert(Role):
    def __init__(self):
        super().__init__()
        self.set_actions([
            BrowserAutomationAction,
            WebSearchAction,
            DataExtractionAction
        ])
```

### **Method 4: Full Role (Complete)**

```python
from metagpt_openmanus_integration import WebAutomationRole
from metagpt.team import Team

# Create team with web automation capability
team = Team()
team.hire([WebAutomationRole()])

# Team can now use OpenManus
result = await team.run("Research competitors and create report")
```

---

## 🚀 Execution Flow

### **Synchronous View:**

```
MetaGPT starts
    ↓
Loads integration module
    ↓
Creates WebAutomationRole
    ↓
Role receives task
    ↓
Calls OpenManusAction.run()
    ↓
OpenManusAction imports OpenManus
    ↓
Creates Agent instance
    ↓
Agent.run() executes
    ↓
Returns result
    ↓
MetaGPT continues
```

### **Asynchronous View:**

```python
# All async/await - non-blocking

async def metagpt_workflow():
    # MetaGPT orchestration
    action = OpenManusAction()
    
    # Awaits OpenManus completion
    result = await action.run("task")
    
    # OpenManus internally awaits:
    # - LLM API calls
    # - MCP tool execution
    # - Browser operations
    
    # Result returns when complete
    return result
```

---

## 💾 Shared Resources

Both MetaGPT and OpenManus access:

### **1. Neo4j Database**
```yaml
# Both use same connection
uri: "bolt://localhost:7687"
username: "neo4j"
password: "BumBleBtuna1011*"
```

### **2. Redis Cache**
```yaml
# Both use same Redis
host: "localhost"
port: 6379
```

### **3. Ollama Embeddings**
```yaml
# Both use same Ollama
base_url: "http://localhost:11434/v1"
model: "nomic-embed-text:v1.5"
```

### **4. File System**
```
/home/thedoc/metagpt/
├── metagpt/              # MetaGPT code
├── OpenManus/            # OpenManus code
├── config/
│   └── config2.yaml      # MetaGPT config
└── OpenManus/config/
    └── config.toml       # OpenManus config
```

---

## 🎓 Why This Architecture?

### **Advantages:**

1. **No Network Overhead**
   - Direct Python calls are fastest
   - No serialization/deserialization
   - No network latency

2. **Tight Integration**
   - MetaGPT has full control
   - Can pass complex Python objects
   - Shared memory space

3. **Simple Debugging**
   - Single process to debug
   - Shared logs
   - Easy to trace execution

4. **Resource Sharing**
   - Same database connections
   - Shared cache
   - Single conda environment

5. **Clean Separation**
   - MetaGPT = orchestration
   - OpenManus = web automation
   - Each does what it's best at

---

## 🔍 Comparison with Other Approaches

### **Current: Direct Import**
```python
from app.agent import Agent
agent = Agent()
result = await agent.run(instruction)
```
✅ Fast, simple, tight integration

### **Alternative 1: HTTP API**
```python
import httpx
response = await httpx.post(
    "http://localhost:8000/execute",
    json={"instruction": instruction}
)
```
❌ Slower, more complex, network overhead

### **Alternative 2: Message Queue**
```python
import redis
redis.publish("openmanus", instruction)
result = await redis.blpop("results")
```
❌ Async complexity, harder to debug

### **Alternative 3: Subprocess**
```python
import subprocess
result = subprocess.run(
    ["python", "openmanus.py", instruction],
    capture_output=True
)
```
❌ Slow startup, no state sharing

---

## ✅ Summary

**MetaGPT → OpenManus Connection:**

| Aspect | Details |
|--------|---------|
| **Connection Type** | Direct Python import |
| **Protocol** | Python function calls |
| **Transport** | In-process (same interpreter) |
| **Data Format** | Python objects (strings, dicts) |
| **Network** | None (local only) |
| **Latency** | Microseconds (function call) |
| **Complexity** | Very simple |

**Then OpenManus connects to:**
- **DeepSeek** via REST API (HTTPS)
- **MCP Server** via JSON-RPC 2.0 (stdio)

**Three different protocols, three different purposes:**
1. Python calls (MetaGPT ↔ OpenManus)
2. REST API (OpenManus ↔ DeepSeek)
3. JSON-RPC (OpenManus ↔ Tools)

**Result:** Fast, clean, efficient integration! 🚀

---

**Last Updated**: October 31, 2025  
**Integration Type**: Direct Python Import  
**Location**: `/home/thedoc/metagpt/metagpt_openmanus_integration.py`
