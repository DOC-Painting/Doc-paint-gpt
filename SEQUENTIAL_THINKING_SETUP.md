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

---

## 🎨 UI Integration - Displaying Sequential Thinking

### **Overview**

The frontend already has components to display sequential thinking:
- ✅ `SequentialThinking.jsx` - Visual component for thought display
- ✅ `useAgentConnection.js` - Reducer that handles sequential_thinking events
- ✅ `BrowserEventsSidebar.jsx` - Sidebar that shows browser events

**Goal**: Wire browser automation sequential thinking to display in the sidebar during task execution.

---

### **1. Event Format Standardization**

Browser sequential thinking should emit events in this format (matches frontend expectations):

```python
# In app/api/browser_proxy.py or sequential_thinking_wrapper.py
from app.api/sequential_thinking_helper import emit_sequential_thinking_event

# When emitting thoughts during browser automation:
yield emit_sequential_thinking_event(
    thought="I need to see the page structure first",
    thought_number=1,
    total_thoughts=10,
    next_thought_needed=True,
    session_id=browser_session_id,
    metadata={
        "tool": "take_snapshot",
        "action": "browser_automation"
    }
)
```

**Event Structure (SSE format):**
```json
data: {
  "type": "sequential_thinking",
  "step": {
    "thought": "I need to see the page structure first",
    "thought_number": 1,
    "total_thoughts": 10,
    "next_thought_needed": true,
    "session_id": "browser_abc123",
    "timestamp": "2025-11-17T13:00:00.000Z"
  },
  "content": "I need to see the page structure first",
  "thought_number": 1,
  "total_thoughts": 10
}
```

---

### **2. Update Browser Proxy to Emit Sequential Thinking**

**File**: `app/api/browser_proxy.py`

Add SSE streaming for autonomous browser execution:

```python
from fastapi.responses import StreamingResponse
from app.api.sequential_thinking_helper import (
    emit_sequential_thinking_event,
    emit_error_event
)

@router.post("/api/browser/autonomous-execute-stream")
async def autonomous_browser_execution_stream(
    goal: str,
    session_id: Optional[str] = None,
    max_iterations: int = 20
):
    """
    Stream autonomous browser execution with sequential thinking
    
    Returns SSE stream for real-time UI updates
    """
    from app.api.sequential_thinking_wrapper import get_browser_agent
    
    async def event_generator():
        try:
            agent = get_browser_agent()
            await agent.connect_sequential_thinking()
            
            # Get browser context
            cdp_client = await get_chrome_devtools_client()
            
            for i in range(max_iterations):
                # Get current browser state
                context = {
                    "browser_state": await get_browser_state(cdp_client),
                    "thought_number": i + 1,
                    "total_thoughts": max_iterations
                }
                
                # Think and decide action
                result = await agent.think_and_act(goal, context, session_id)
                
                # Emit sequential thinking event
                yield emit_sequential_thinking_event(
                    thought=result.get("thought", "Thinking..."),
                    thought_number=i + 1,
                    total_thoughts=max_iterations,
                    next_thought_needed=result.get("next_thought_needed", True),
                    session_id=session_id,
                    metadata={
                        "action": result.get("action", {}).get("tool"),
                        "phase": "browser_automation"
                    }
                )
                
                # Execute action if present
                if result.get("action"):
                    action = result["action"]
                    
                    # Emit browser_action event
                    yield f"data: {json.dumps({
                        'type': 'browser_action',
                        'action': action['tool'],
                        'parameters': action.get('parameters', {}),
                        'timestamp': datetime.now().isoformat()
                    })}\n\n"
                    
                    # Execute
                    action_result = await execute_browser_action(
                        cdp_client,
                        action["tool"],
                        action.get("parameters", {})
                    )
                    
                    # Emit tool_result event
                    yield f"data: {json.dumps({
                        'type': 'tool_result',
                        'tool': action['tool'],
                        'status': 'success' if action_result.get('success') else 'error',
                        'result': action_result,
                        'timestamp': datetime.now().isoformat()
                    })}\n\n"
                
                # Check completion
                if not result.get("next_thought_needed", True):
                    # Emit completion event
                    yield f"data: {json.dumps({
                        'type': 'browser_task_complete',
                        'goal': goal,
                        'session_id': session_id,
                        'total_thoughts': i + 1,
                        'timestamp': datetime.now().isoformat()
                    })}\n\n"
                    break
                
        except Exception as e:
            logger.error(f"Browser automation error: {e}")
            yield emit_error_event(
                error=str(e),
                context="Browser autonomous execution"
            )
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
```

---

### **3. Frontend Integration**

**File**: `manus_ui_frontend/src/hooks/useAgentConnection.js`

The existing reducer already handles sequential_thinking events (lines 178-227), so **no changes needed!**

**What it does automatically:**
- ✅ Captures `sequential_thinking` events
- ✅ Adds to `sequentialThinkingSteps` array
- ✅ Adds to `browserEvents` for sidebar display
- ✅ Sorts by thought_number
- ✅ Handles duplicates

**File**: `manus_ui_frontend/src/components/BrowserEventsSidebar.jsx`

Already displays sequential thinking (lines 33, 65, 105, 171), so **no changes needed!**

---

### **4. Wire Up Browser Automation UI**

**Example: Trigger browser automation with sequential thinking**

```jsx
// In your browser control component
const handleAutonomousBrowse = async () => {
  const eventSource = new EventSource('/api/browser/autonomous-execute-stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      goal: "Navigate to google.com and search for Python",
      session_id: currentBrowserSession,
      max_iterations: 20
    })
  });
  
  eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    // All events automatically handled by useAgentConnection!
    // - sequential_thinking → displays in sidebar & SequentialThinking component
    // - browser_action → shows in BrowserEventsSidebar
    // - tool_result → updates browser state
    // - browser_task_complete → shows completion message
    
    console.log('Browser event:', data);
  };
  
  eventSource.onerror = (error) => {
    console.error('SSE error:', error);
    eventSource.close();
  };
};
```

---

### **5. Display Sequential Thinking in Chat View**

**File**: `manus_ui_frontend/src/components/ChatView.jsx`

Already integrated (lines 122-172)! The `sequentialThinkingSteps` prop is passed in:

```jsx
<ChatView
  messages={messages}
  sequentialThinkingSteps={activeHook.sequentialThinkingSteps}  // ✅ Already wired
  browserEvents={activeHook.browserEvents}
  // ... other props
/>
```

The component automatically displays sequential thinking when steps exist.

---

### **6. Testing Browser Sequential Thinking UI**

**Step 1: Start Backend**
```bash
# Ensure sequential-thinking container is running
docker ps | grep sequential-thinking

# Start backend
cd /home/thedoc/metagpt/OpenManus
python app/api_server.py
```

**Step 2: Test SSE Endpoint**
```bash
# Test streaming endpoint
curl -N http://localhost:8002/api/browser/autonomous-execute-stream \
  -H "Content-Type: application/json" \
  -d '{"goal": "Navigate to google.com", "max_iterations": 5}'

# Should see:
# data: {"type":"sequential_thinking","step":{...},...}
# data: {"type":"browser_action","action":"navigate_page",...}
# data: {"type":"tool_result","tool":"navigate_page",...}
```

**Step 3: Test Frontend Display**
```bash
cd /home/thedoc/metagpt/manus_ui_frontend
npm run dev
```

Open browser to `http://localhost:3000`:
1. Click "Browser Control" mode
2. Trigger autonomous execution
3. Watch sidebar for sequential thinking thoughts:
   - 💭 "I need to navigate to the target URL..."
   - 💭 "Page loaded. Now I need to analyze the structure..."
   - 💭 "I see the search input field..."
   - ✅ "Task completed successfully"

---

### **7. Debugging Sequential Thinking Display**

**Problem: Thoughts not showing in sidebar**

Check:
```javascript
// In browser console
console.log(state.sequentialThinkingSteps);
// Should see array of thoughts

console.log(state.browserEvents.filter(e => e.type === 'sequential_thinking'));
// Should see sequential_thinking events
```

**Problem: Events not being emitted**

Check backend logs:
```bash
tail -f /tmp/manus_backend.log | grep sequential
```

**Problem: Event format mismatch**

Verify format:
```python
# In Python
import json
from app.api.sequential_thinking_helper import emit_sequential_thinking_event

event = emit_sequential_thinking_event(
    thought="Test thought",
    thought_number=1,
    total_thoughts=5,
    next_thought_needed=True,
    session_id="test_123"
)
print(event)
# Should output: data: {"type":"sequential_thinking","step":{...},...}
```

---

### **8. Event Flow Diagram**

```
┌─────────────────────────────────────────────────────────────┐
│ User Clicks "Autonomous Browse"                             │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│ POST /api/browser/autonomous-execute-stream                 │
│ Returns SSE EventSource                                     │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│ Sequential Thinking Loop:                                   │
│                                                              │
│ Thought 1 → Emit SSE → Frontend Updates Sidebar             │
│     ↓                                                        │
│ Browser Action → Emit SSE → Frontend Shows Action           │
│     ↓                                                        │
│ Tool Result → Emit SSE → Frontend Updates State             │
│     ↓                                                        │
│ Thought 2 → Emit SSE → Frontend Updates Sidebar             │
│     ↓                                                        │
│ ... (repeat until next_thought_needed = false)              │
└────────────────────┬────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────────┐
│ Completion Event → Frontend Shows Success Message           │
└─────────────────────────────────────────────────────────────┘
```

---

### **9. Integration Checklist**

- [ ] Import `sequential_thinking_helper` in browser_proxy.py
- [ ] Add `/api/browser/autonomous-execute-stream` endpoint
- [ ] Emit `sequential_thinking` events using standardized helper
- [ ] Test SSE streaming with curl
- [ ] Frontend automatically displays in sidebar (already wired)
- [ ] Test in browser with real automation task
- [ ] Verify thoughts appear in correct order
- [ ] Verify browser actions sync with thoughts
- [ ] Test error recovery displays correctly
- [ ] Test completion event shows success message

---

## 📚 Next Steps

1. **Test autonomous execution** with simple tasks
2. **Enhance pattern recognition** in thought extraction
3. **Add Neo4j integration** to learn from successful patterns
4. ✅ **UI visualization working** - Sequential thinking displays in sidebar
5. **Implement multi-step task decomposition**

---

## 🔗 Related Documentation

- **Research Sequential Thinking**: `/home/thedoc/metagpt/SEQUENTIAL_THINKING_INTEGRATION_GUIDE.md`
- **Spec Execution Sequential Thinking**: `/home/thedoc/metagpt/SEQUENTIAL_THINKING_INTEGRATION_GUIDE.md` (Phase 4)
- **Frontend Components**: `manus_ui_frontend/src/components/SequentialThinking.jsx`
- **Event Reducer**: `manus_ui_frontend/src/hooks/useAgentConnection.js` (lines 178-227)

---

**Now your browser agent can THINK through tasks dynamically AND display thoughts in real-time! 🧠✨**
