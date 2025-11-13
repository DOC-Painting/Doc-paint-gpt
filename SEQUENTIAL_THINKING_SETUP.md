# 🧠 Sequential Thinking Integration Setup

## Overview

Integrates the sequential-thinking MCP server for dynamic, reflective reasoning during browser automation tasks.

---

## 📋 Prerequisites

1. **Sequential Thinking Source Code**
   ```bash
   cd /home/thedoc/metagpt
   
   # Clone the MCP servers repo
   git clone https://github.com/modelcontextprotocol/servers.git mcp-servers
   
   # Copy sequential-thinking to OpenManus
   cp -r mcp-servers/src/sequentialthinking OpenManus/src/sequentialthinking
   ```

2. **Docker Setup**
   - Docker and docker-compose installed
   - Node.js 22+ (for local testing)

---

## 🚀 Build & Deploy

### **1. Build the Sequential Thinking Container**

```bash
cd /home/thedoc/metagpt/OpenManus

# Build using the original Dockerfile (simpler!)
docker build -t mcp/sequentialthinking -f src/sequentialthinking/Dockerfile .

# Tag for your docker-compose
docker tag mcp/sequentialthinking manus-sequential-thinking:latest
```

### **2. Update Docker Compose**

Already configured in `docker-compose.unified.yml`:

```yaml
sequential-thinking:
  build:
    context: .
    dockerfile: Dockerfile.sequential-thinking
  container_name: manus-sequential-thinking
  restart: unless-stopped
  stdin_open: true
  tty: true
  networks:
    - manus-network
```

### **3. Start All Services**

```bash
# Start everything (sandbox + sequential-thinking)
docker-compose -f docker-compose.unified.yml up -d

# Verify sequential-thinking is running
docker ps | grep sequential-thinking
docker logs manus-sequential-thinking
```

---

## 🔧 Integration with Browser Control

### **Python Wrapper Created**

`app/api/sequential_thinking_wrapper.py` provides:
- **SequentialThinkingBrowserAgent** - Autonomous reasoning + browser actions
- **think_and_act()** - Execute reasoning step and determine next action
- Connects via Docker exec to the MCP server

### **How It Works**

```python
# 1. Agent receives task
goal = "Login to website"

# 2. Get current browser context
context = await get_browser_state(cdp_client)

# 3. Think and decide action
agent = get_browser_agent()
result = await agent.think_and_act(goal, context, session_id)

# Result:
{
    "thought": "I need to see the page structure first",
    "action": {"tool": "take_snapshot", "parameters": {...}},
    "next_thought_needed": True,
    "thought_number": 1
}

# 4. Execute action via browser proxy
await browser_execute(result["action"])

# 5. Get new context and repeat
# Loop until next_thought_needed == False
```

---

## 📊 Reasoning Flow Example

```
┌─────────────────────────────────────────┐
│ THOUGHT 1: "I need to see the page"     │
│ Action: take_snapshot                   │
│ next_thought_needed: true               │
└──────────────┬──────────────────────────┘
               ↓
       Execute take_snapshot
               ↓
┌─────────────────────────────────────────┐
│ THOUGHT 2: "I see email input as        │
│ element 2. I'll fill it."               │
│ Action: fill(element_number=2, ...)     │
│ next_thought_needed: true               │
└──────────────┬──────────────────────────┘
               ↓
       Execute fill
               ↓
┌─────────────────────────────────────────┐
│ THOUGHT 3: "Email filled. Now click     │
│ submit button (element 5)"              │
│ Action: click(element_number=5)         │
│ next_thought_needed: true               │
└──────────────┬──────────────────────────┘
               ↓
       Execute click
               ↓
┌─────────────────────────────────────────┐
│ THOUGHT 4: "Page navigated. Login       │
│ successful. Task complete."             │
│ Action: None                            │
│ next_thought_needed: false ✓            │
└─────────────────────────────────────────┘
```

---

## 🔌 API Integration

### **Add to browser_proxy.py**

```python
from app.api.sequential_thinking_wrapper import get_browser_agent

@router.post("/browser/autonomous-execute")
async def autonomous_browser_execution(
    goal: str,
    session_id: Optional[str] = None,
    max_iterations: int = 20
):
    """
    Autonomous browser task execution with sequential thinking.
    
    Args:
        goal: Task objective (e.g., "Login to website")
        session_id: Browser session ID
        max_iterations: Max reasoning steps
    
    Returns:
        Complete execution trace with all thoughts and actions
    """
    from app.api.browser_session_manager_advanced import get_session_manager
    
    # Get or create session
    session_mgr = get_session_manager()
    session = session_mgr.get_or_create_session(session_id, goal=goal)
    
    # Get browser agent
    agent = get_browser_agent()
    
    # Get CDP client
    cdp_client = await get_chrome_devtools_client()
    
    # Execution trace
    trace = {
        "goal": goal,
        "session_id": session.session_id,
        "thoughts": [],
        "actions": [],
        "success": False
    }
    
    # Autonomous execution loop
    for i in range(max_iterations):
        # Get current context
        context = {
            "browser_state": await get_browser_state(cdp_client),
            "available_tools": await get_available_tools(cdp_client),
            "thought_number": i + 1,
            "total_thoughts": max_iterations
        }
        
        # Think and decide
        result = await agent.think_and_act(goal, context, session.session_id)
        
        # Record thought
        trace["thoughts"].append({
            "number": i + 1,
            "thought": result.get("thought"),
            "timestamp": datetime.now().isoformat()
        })
        
        # Execute action if determined
        if result.get("action"):
            action_result = await execute_browser_action(
                cdp_client,
                result["action"]["tool"],
                result["action"]["parameters"]
            )
            
            trace["actions"].append({
                "number": i + 1,
                "action": result["action"],
                "result": action_result,
                "timestamp": datetime.now().isoformat()
            })
        
        # Check if complete
        if not result.get("next_thought_needed", True):
            trace["success"] = True
            trace["completion_reason"] = "Task completed by agent"
            break
    
    else:
        trace["completion_reason"] = "Max iterations reached"
    
    return trace
```

---

## 🧪 Testing

### **1. Test Sequential Thinking Connection**

```bash
# Test Docker exec connection
docker exec -i manus-sequential-thinking node dist/index.js
```

### **2. Test Python Wrapper**

```python
from app.api.sequential_thinking_wrapper import get_browser_agent

agent = get_browser_agent()
await agent.connect_sequential_thinking()

# Should log: "✅ Connected to sequential-thinking MCP server"
```

### **3. Test Full Autonomous Execution**

```bash
# Via curl
curl -X POST http://localhost:8002/api/browser/autonomous-execute \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Navigate to google.com and search for Python",
    "max_iterations": 10
  }'

# Response: Complete trace of thoughts and actions
```

---

## 📝 Reasoning Pattern Configuration

### **Customize Thought Extraction**

Edit `_extract_action_from_thought()` in `sequential_thinking_wrapper.py`:

```python
def _extract_action_from_thought(self, thought: str, context: Dict) -> Optional[Dict]:
    """Add custom patterns for your use case."""
    
    # Example: Detect "scroll down"
    if "scroll down" in thought.lower():
        return {
            "tool": "scroll_down",
            "parameters": {"amount": 500}
        }
    
    # Example: Detect "evaluate X"
    if "evaluate" in thought.lower() or "run script" in thought.lower():
        script_match = re.search(r'`([^`]+)`', thought)
        if script_match:
            return {
                "tool": "evaluate_script",
                "parameters": {"function": script_match.group(1)}
            }
    
    # Add more patterns as needed
```

---

## 🎯 Key Features

1. **Dynamic Reasoning** - Agent adjusts strategy based on results
2. **Self-Termination** - Knows when task is complete
3. **Error Recovery** - Can revise approach on failures
4. **Context Preservation** - Uses session manager for continuity
5. **Pattern Learning** - Could be enhanced with Neo4j integration

---

## 🔄 Integration with Existing Systems

### **Combines With:**

- ✅ **Browser Proxy** - Executes determined actions
- ✅ **Session Manager** - Preserves reasoning chain
- ✅ **Visual Grounding** - Can request annotated screenshots
- ✅ **Neo4j Memory** - Could store successful reasoning patterns
- ✅ **Chrome DevTools MCP** - Uses all 26 browser tools

---

## 🚨 Troubleshooting

### **Problem: "Sequential thinking tool not found"**

**Solution:**
```bash
# Rebuild the container
docker-compose -f docker-compose.unified.yml build sequential-thinking

# Restart
docker-compose -f docker-compose.unified.yml up -d sequential-thinking

# Check logs
docker logs manus-sequential-thinking
```

### **Problem: "Failed to connect to sequential-thinking"**

**Solution:**
```bash
# Ensure container is running
docker ps | grep sequential-thinking

# Test direct connection
docker exec -i manus-sequential-thinking node dist/index.js

# Check network connectivity
docker network inspect manus-network
```

### **Problem: TypeScript build fails**

**Solution:**
```bash
# Check if src/sequentialthinking exists
ls -la OpenManus/src/sequentialthinking

# If missing, copy from MCP servers repo
git clone https://github.com/modelcontextprotocol/servers.git
cp -r servers/src/sequentialthinking OpenManus/src/
```

---

## 📚 Next Steps

1. **Test autonomous execution** with simple tasks
2. **Enhance pattern recognition** in thought extraction
3. **Add Neo4j integration** to learn from successful patterns
4. **Create UI visualization** for reasoning chain
5. **Implement multi-step task decomposition**

---

**Now your browser agent can THINK through tasks dynamically! 🧠**
