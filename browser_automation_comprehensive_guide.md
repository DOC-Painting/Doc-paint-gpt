# OpenManus Browser Automation System - Comprehensive Guide

## 🎯 Centralized Tool Access

### Primary Unified Endpoint

**POST /api/browser/execute** → Master controller for all browser operations

```json
{
  "session_id": "abc123",           // Optional: Resume session
  "goal": "Login to website",       // Optional: For new sessions  
  "tool": "take_snapshot",          // Tool to execute
  "parameters": {"verbose": true},  // Tool parameters
  "thought": "I need to see...",    // Current reasoning step
  "thought_number": 1,              // Which thought in sequence
  "needs_more_thoughts": true       // Continue reasoning
}
```

### Helper Endpoints (Read-only)

**GET /api/browser/tools** → Lightweight tool discovery
**GET /api/browser/state** → Current browser snapshot  
**GET /api/browser/annotated-screenshot** → Vision-enabled screenshots
**GET /api/browser/vision-context** → Multimodal context

### Chrome DevTools Discovery Workflow (Port 9222)

Browser Session Manager automatically keeps the rotary catalog in sync with the sandboxed Chromium instance by monitoring the DevTools interface:

1. **Health Check** – Poll `http://localhost:9222/json/version` from inside the sandbox (or `http://localhost:19222/json/version` via the host proxy) to confirm the debugging endpoint is available.
2. **Protocol Fetch** – Retrieve the full schema with `http://localhost:9222/json/protocol` (`19222` on the host) to obtain every `{domain, command}` definition exposed by Chrome DevTools.
3. **Normalization** – Convert each command into a `ToolRecord` (name, description, parameters, prerequisites) and bundle common workflows (e.g., enable → query → act) into ordered `ToolRecipe` definitions.
4. **Catalog Updates** – Push the normalized schemas into the rotary tool catalog and upsert embeddings + metadata into Qdrant using shared UUIDs so the orchestrator can retrieve them semantically.
5. **Reminder Cadence** – On the first session touch the manager serves the full schema set; subsequent turns fall back to "reminder" payloads while the rotary/Vector DB keeps the complete list hot-loaded.

```bash
# Example host-side refresh
curl -sS http://localhost:19222/json/protocol | jq '.version.protocolVersion'
```

---

## 🚀 Browser Control Prompt Template

Use this prompt when working with browser automation:

```
You are controlling a browser through Chrome DevTools Protocol (CDP). You have access to comprehensive browser automation capabilities including:

**CAPABILITIES:**
- Full page interaction (click, drag, fill, hover, upload)
- Navigation control (open tabs, switch pages, navigate URLs)
- Real-time debugging (console logs, network monitoring)
- Performance analysis (trace analysis, insights)
- Device emulation (viewport resize, device simulation)
- JavaScript execution and inspection

**THINKING PROCESS:**
For complex tasks, use sequential thinking to break down your approach:

1. **Goal Definition**: Clear task objective
2. **Step Planning**: Logical breakdown of actions  
3. **Context Analysis**: Current page state assessment
4. **Action Execution**: Execute planned actions
5. **Result Validation**: Verify outcomes

**VISION INTEGRATION:**
You can see and reference numbered elements in screenshots:
- Take annotated screenshots for visual understanding
- Reference elements by green numbers in responses
- Get comprehensive visual + semantic context

**SMART CONTEXT:**
- Sessions preserve context across multiple calls
- Automatic cleanup after 30min inactivity
- Context preservation for complex workflows
- Reasoning chain tracking

**BEST PRACTICES:**
- Start with clear goal and use sequential thinking
- Take snapshots to understand page structure
- Use appropriate tools for each task type
- Validate actions with visual feedback
- Monitor console for errors and network activity
```

---

## 🛠️ Available Browser Tools (26 Total)

### Input Automation (8 tools)
- `click` → Click elements by selector or UID
- `drag` → Drag elements to new positions  
- `fill` → Input text into form fields
- `fill_form` → Complete entire forms automatically
- `handle_dialog` → Handle JavaScript alerts/confirms
- `hover` → Mouse hover for dropdowns/tooltips
- `press_key` → Keyboard shortcuts and typing
- `upload_file` → File upload to input elements

### Navigation (6 tools) 
- `close_page` → Close current tab
- `list_pages` → List all open browser tabs
- `navigate_page` → Navigate to any URL
- `new_page` → Open new tab with URL
- `select_page` → Switch between tabs
- `wait_for` → Wait for page/element conditions

### Debugging (5 tools)
- `evaluate_script` → Execute JavaScript expressions
- `get_console_message` → Retrieve specific console logs
- `list_console_messages` → Get recent JavaScript errors
- `take_screenshot` → Capture current page viewport
- `take_snapshot` → Get accessibility tree with UIDs

### Network (2 tools)
- `get_network_request` → Inspect specific HTTP requests
- `list_network_requests` → Monitor network activity

### Performance (3 tools)
- `performance_analyze_insight` → Analyze performance metrics
- `performance_start_trace` → Begin performance profiling
- `performance_stop_trace` → End and retrieve trace data

### Emulation (2 tools)
- `emulate` → Emulate mobile devices/browsers
- `resize_page` → Change viewport dimensions

---

## 🔗 Advanced Learning Resources

### Chrome DevTools Protocol (CDP)
- [CDP Documentation](https://chromedevtools.github.io/devtools-protocol/)
- [Chrome DevTools API Reference](https://developer.chrome.com/docs/devtools/)


### Browser Automation Best Practices
- [Playwright Best Practices](https://playwright.dev/docs/best-practices)
- [Selenium WebDriver Guide](https://selenium-python.readthedocs.io/)
- [Web Accessibility Testing](https://web.dev/accessibility/)

### Performance & Debugging
- [Performance API Guide](https://developer.mozilla.org/en-US/docs/Web/API/Performance)
- [Network Monitoring Techniques](https://web.dev/performance/)
- [Memory Leak Detection](https://developer.chrome.com/docs/devtools/memory-problems/)

---

## 📋 Tool Call Rotary (Client Interface)

### Quick Reference Matrix

| Task Type | Primary Tool | Helper Tools |
|-----------|-------------|-------------|
| **Page Navigation** | `navigate_page` | `take_snapshot`, `evaluate_script` |
| **Form Filling** | `fill_form` | `click`, `press_key`, `take_screenshot` |
| **Data Extraction** | `take_snapshot` | `evaluate_script`, `list_console_messages` |
| **Visual Analysis** | `take_screenshot` | `annotated-screenshot`, `vision-context` |
| **Error Debugging** | `list_console_messages` | `get_console_message`, `evaluate_script` |
| **Network Monitoring** | `list_network_requests` | `get_network_request`, `performance_analyze_insight` |
| **Performance Analysis** | `performance_start_trace` | `performance_stop_trace`, `evaluate_script` |
| **Mobile Testing** | `emulate` | `resize_page`, `take_screenshot` |

### Sequential Thinking Integration

For complex browser tasks, use this workflow:

```json
{
  "thought": "I need to systematically approach this login process",
  "thought_number": 1,
  "total_thoughts": 4,
  "next_thought_needed": true,
  "tool": "take_snapshot",
  "parameters": {"verbose": true}
}
```

**Step 1**: Analyze current page state
**Step 2**: Identify login elements  
**Step 3**: Execute login sequence
**Step 4**: Verify success and next actions

---

## 🎯 Example Use Cases

### 1. Automated Testing
```json
{
  "goal": "Test login flow",
  "tool": "navigate_page", 
  "parameters": {"url": "https://example.com/login"}
}
```

### 2. Data Scraping
```json
{
  "goal": "Extract product data",
  "tool": "take_snapshot",
  "parameters": {"verbose": true}
}
```

### 3. Form Automation
```json
{
  "goal": "Complete registration form",
  "tool": "fill_form",
  "parameters": {"data": {"username": "test", "email": "test@example.com"}}
}
```

### 4. Performance Monitoring
```json
{
  "goal": "Profile page load time",
  "tool": "performance_start_trace",
  "parameters": {"categories": ["navigation", "scripting"]}
}
```

---

## ⚡ Advanced Capabilities

### Session Management
- Persistent context across requests
- Automatic cleanup after 30min
- Multi-step workflow support
- Error recovery and retry logic

### Vision Integration  
- Real-time screenshot analysis
- Element identification and tracking
- Visual feedback for actions
- Multimodal understanding

### Smart Context Preservation
- First call: Full state + tools
- Subsequent calls: Diffs only
- Reasoning chain tracking
- Contextual hints and suggestions

### Error Handling
- Comprehensive error reporting
- Automatic retry mechanisms
- Fallback tool selection
- Debug information collection

---

## 🔧 Implementation Notes

This browser automation system provides enterprise-grade web automation through a simple API interface. The Chrome DevTools Protocol integration ensures maximum compatibility and performance across modern web applications.

**Key Benefits:**
- 🔄 **Unified Interface**: Single endpoint for all browser operations
- 🧠 **Sequential Thinking**: Built-in reasoning for complex tasks  
- 👁️ **Vision-Enabled**: Visual understanding and element tracking
- 📊 **Performance Monitoring**: Real-time metrics and profiling
- 🛡️ **Robust Error Handling**: Automatic recovery and debugging
- 📱 **Multi-Device**: Support for desktop and mobile testing