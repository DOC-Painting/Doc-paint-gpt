# 🌐 Browser Integration Implementation Plan

## Project Overview
Build a production-ready browser automation system with:
- **Visual Intelligence**: VNC streaming + Rango extension + qwen3-vl:4b vision analysis
- **Structural Intelligence**: Chrome DevTools MCP for DOM/Network/Console data
- **Automation**: browser-use library with element indexing
- **Hardware**: Optimized for i9 + RTX 4070 Ti Super (16GB VRAM)

---

## 🏗️ **System Architecture**

### **Two-Channel Communication System:**

```
┌─────────────────────────────────────────────────────────┐
│  Docker Container (manus-browser)                       │
│  ┌───────────────────────────────────────────────────┐  │
│  │  Xvfb Virtual Display (:99)                       │  │
│  │  ┌─────────────────────────────────────────────┐  │  │
│  │  │  Chromium Browser                           │  │  │
│  │  │  - Rango extension (element labeling)       │  │  │
│  │  │  - DevTools enabled (--remote-debugging)    │  │  │
│  │  └─────────────────────────────────────────────┘  │  │
│  └───────────────────────────────────────────────────┘  │
│           ↓                              ↓               │
│    Port 6080 (VNC)              Port 9222 (CDP)         │
│    WebSocket Video              HTTP/WebSocket API       │
└─────────────────────────────────────────────────────────┘
         ↓                                    ↓
         ↓                                    ↓
┌────────────────────┐          ┌─────────────────────────┐
│  Frontend UI       │          │  Backend Python         │
│  (React)           │          │  (api_server.py)        │
├────────────────────┤          ├─────────────────────────┤
│  BrowserTab.jsx    │          │  browser-use library    │
│  └─ react-vnc      │          │  └─ Controls browser    │
│     component      │          │                         │
│                    │          │  DevTools MCP Server    │
│  Shows: Live video │          │  └─ Reads DOM/Network   │
│  User: Just views  │          │                         │
│  No control        │          │  screenshot_manager     │
│                    │          │  └─ qwen3-vl analysis   │
└────────────────────┘          └─────────────────────────┘
```

**Legend:**

- `browser-use library` issues all navigation/click actions described by the sequential-thinking plan; every action returns enriched results via the BrowserService.
- `screenshot_manager` captures the viewport after each action and runs qwen3-vl analysis, feeding structured overlays back to the agent alongside DOM data from DevTools.
- The SERP parser and DOM capture manager (detailed below) are invoked from the Backend Python box immediately after relevant browser-use calls.

### **Port Functions:**

- **Port 6080 (WebSocket VNC)** = 👀 **Eyes**
  - Frontend sees live browser
  - Visual display only
  - No control capabilities

- **Port 9222 (Chrome DevTools Protocol)** = 🤲 **Hands** + 🧠 **Brain**
  - Backend controls browser (browser-use)
  - Backend reads browser data (DevTools MCP)
  - Full automation + inspection

### **Research Flow Enforcement Modules:**

- **Sequential Thinking Orchestrator** – existing planner that produces the step-by-step workflow the browser automation must fulfil.
- **SERP Parser Helper** – auto-parses Google SERPs (top five organic results) to seed exploration with structured `{title, url, snippet, relevance_score}` data.
- **DOM Capture Manager** – wraps `extract_content` with 500 KB, content-aware truncation and compression, and merges results with screenshot/vision payloads.
- **Exploration Tracker** – session state that counts successful DOM captures, handles `/skip_quota` overrides, and escalates repeated failures.
- **Observation Logger** – streams structured JSON events and metrics (success rate, payload size, latency) for downstream monitoring and UI progress indicators.

### **Browser-use Tooling Surface:**

The backend exposes all 17 browser-use actions. Sequential thinking plans choose among them, while BrowserService attaches screenshots, vision analysis, DOM payloads, and metrics after every successful call.

- **Navigation & Tab Control**
  - `go_to_url` / `navigate` – load target URLs; primary entry point for each exploration step.
  - `go_back` – step backward in history when a path proves irrelevant.
  - `open_tab` – open a new tab for parallel investigations.
  - `close_tab` – close tabs to reduce clutter.
  - `switch_tab` – jump between open tabs by index.
- **Search**
  - `web_search` – perform Google queries; immediately followed by SERP parsing.
- **Interaction**
  - `click_element` – interact with overlay-numbered elements.
  - `input_text` – fill inputs by index.
  - `send_keys` – dispatch key combinations (e.g., shortcuts, Enter).
  - `press_key` – (if exposed) single key presses for granular control.
- **Scrolling & Positioning**
  - `scroll_down` / `scroll_up` – move by pixel amounts when page metrics indicate more content.
  - `scroll_to_text` – jump directly to text anchors.
- **Form Utilities**
  - `get_dropdown_options` – inspect dropdown contents prior to selection.
  - `select_dropdown_option` – choose a dropdown value by index/text.
- **Timing & Extraction**
  - `wait` – pause for animations, loads, or throttled resources.
  - `extract_content` – gather DOM/text via the DOM Capture Manager (auto-invoked post-navigation as well).
- **Advanced Automation**
  - `execute_js` – run arbitrary JavaScript for any Playwright-level capability.

These tools map one-to-one with the catalog in `load_browser_use_tools.py`, ensuring the research agent can fall back to any low-level operation needed for complex pages.

---

## ✅ **COMPLETED COMPONENTS**

### 1. Terminal System ✅
- [x] Docker container with ubuntu:latest
- [x] WebSocket connection (`/api/terminal-ws`)
- [x] Frontend TerminalTab.jsx with AttachAddon
- [x] Auto-reconnection with exponential backoff
- [x] Search, themes, fullscreen features
- [x] Tab persistence (no unmount/remount issues)

### 2. Editor System ✅
- [x] Monaco editor integration
- [x] SSE events for file updates
- [x] Syntax highlighting
- [x] Real-time file streaming

### 3. Vision Analysis Foundation ✅
- [x] screenshot_manager.py created
- [x] qwen3-vl:4b model configured in config2.yaml
- [x] Automatic screenshot analysis in sb_browser_tool.py
- [x] Base64 → PNG → vision analysis pipeline

### 4. Multi-Model LLM Router ✅
- [x] llm_router.py with 4-model architecture
- [x] DeepSeek (cloud) for planning
- [x] qwen3-coder (local) for code generation
- [x] Linux-Buster (local) for terminal commands
- [x] qwen3-vl:4b (local) for vision
- [x] Parallel execution with asyncio.gather()

---

## 🚧 **PHASE 1: Docker Browser Setup**

### 1.1 Create Browser Dockerfile ✅
**File**: `/home/thedoc/metagpt/OpenManus/Dockerfile.browser`

**Tasks**:
- [x] Base image: `mcr.microsoft.com/playwright:v1.56.1-noble`
- [x] Install VNC server (x11vnc, xvfb, websockify)
- [x] Install browser-use library
- [x] Install Playwright browsers
- [x] Download and configure Rango extension
- [x] Set up viewport size (1280x720 recommended)
- [x] Configure Chrome with DevTools port 9222
- [x] Expose ports: 5900 (VNC), 6080 (WebSocket VNC), 9222 (DevTools)

**Example Structure**:
```dockerfile
FROM mcr.microsoft.com/playwright:v1.56.1-noble

# Install VNC + dependencies
RUN apt-get update && apt-get install -y \
    x11vnc \
    xvfb \
    websockify \
    wget \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
RUN pip install --no-cache-dir \
    browser-use \
    playwright \
    chrome-devtools-protocol

# Download Rango extension
RUN mkdir -p /workspace/extensions && \
    wget -O /tmp/rango.zip https://github.com/david-tejada/rango/releases/download/v0.7.0/rango-chromium.zip && \
    unzip /tmp/rango.zip -d /workspace/extensions/rango && \
    rm /tmp/rango.zip

# Create startup script
COPY start_browser.sh /workspace/
RUN chmod +x /workspace/start_browser.sh

WORKDIR /workspace

EXPOSE 5900 6080 9222

CMD ["/workspace/start_browser.sh"]
```

### 1.2 Create Browser Startup Script ✅
**File**: `/home/thedoc/metagpt/OpenManus/start_browser.sh`

**Tasks**:
- [x] Start Xvfb with configured resolution
- [x] Start x11vnc server on port 5900
- [x] Start websockify for VNC WebSocket on port 6080
- [x] Keep container running
- [x] Integrated into start_manus_ui.sh main startup

**Script Structure**:
```bash
#!/bin/bash
export DISPLAY=:99
Xvfb :99 -screen 0 1280x720x24 &
sleep 2
x11vnc -display :99 -forever -shared -rfbport 5900 &
websockify 6080 localhost:5900 &
tail -f /dev/null
```

---

## 🚧 **PHASE 2: Backend Browser Integration**

### 2.1 Refactor sb_browser_tool.py
**File**: `/home/thedoc/metagpt/OpenManus/app/tool/sandbox/sb_browser_tool.py`

**Tasks**:
- [ ] Remove localhost:8003 API calls (doesn't exist)
- [ ] Import browser-use library
- [ ] Create browser instance with Rango extension
- [ ] Enable Chrome DevTools on port 9222
- [ ] Implement browser actions using browser-use
- [ ] Integrate with existing screenshot_manager
- [ ] Add element indexing support
- [ ] Return VNC URL to frontend

**Key Methods to Implement**:
```python
async def _initialize_browser(self):
    """Start browser in Docker with Rango + DevTools"""
    
async def _get_vnc_url(self):
    """Return VNC WebSocket URL for frontend"""
    
async def _execute_browser_action(self, action, **params):
    """Execute browser action with browser-use"""
    
async def _capture_and_analyze(self):
    """Take screenshot, send to qwen3-vl, return analysis"""
```

### 2.2 Create Browser Service Manager
**File**: `/home/thedoc/metagpt/OpenManus/app/browser_service.py`

**Tasks**:
- [ ] Manage Docker browser container lifecycle
- [ ] Start/stop browser container
- [ ] Monitor container health
- [ ] Provide VNC URL endpoint
- [ ] Handle browser crashes/restarts

**Structure**:
```python
class BrowserService:
    async def start_browser_container(self):
        """Start Docker browser with VNC"""
        
    async def get_vnc_url(self):
        """Return ws://localhost:6080 for VNC"""
        
    async def stop_browser_container(self):
        """Clean shutdown"""
```

### 2.3 Add Browser Endpoints to api_server.py
**File**: `/home/thedoc/metagpt/OpenManus/app/api_server.py`

**Tasks**:
- [ ] Add `/api/browser/start` endpoint
- [ ] Add `/api/browser/stop` endpoint
- [ ] Add `/api/browser/vnc-url` endpoint
- [ ] Add `/api/browser/action` endpoint
- [ ] Integrate with SSE stream for browser events

**Endpoints**:
```python
@app.post("/api/browser/start")
async def start_browser():
    """Start browser container and return VNC URL"""
    
@app.get("/api/browser/vnc-url")
async def get_vnc_url():
    """Get VNC WebSocket URL"""
    
@app.post("/api/browser/action")
async def browser_action(action: str, params: dict):
    """Execute browser action"""
```

---

## 🚧 **PHASE 3: Chrome DevTools MCP Integration**

### 3.1 Install Chrome DevTools MCP Server
**File**: `/home/thedoc/metagpt/OpenManus/requirements.txt`

**Tasks**:
- [ ] Add `chrome-devtools-protocol` package
- [ ] Add MCP server dependencies
- [ ] Install and configure

### 3.2 Create DevTools Wrapper
**File**: `/home/thedoc/metagpt/OpenManus/app/devtools_client.py`

**Tasks**:
- [ ] Connect to Chrome on port 9222
- [ ] Implement DOM inspection methods
- [ ] Implement network monitoring
- [ ] Implement console log capture
- [ ] Implement JavaScript execution
- [ ] Create unified data format

**Methods**:
```python
class DevToolsClient:
    async def get_dom_tree(self):
        """Get full DOM structure"""
        
    async def get_element_by_selector(self, selector):
        """Get specific element details"""
        
    async def get_network_logs(self):
        """Get network requests/responses"""
        
    async def get_console_logs(self):
        """Get console messages"""
        
    async def execute_javascript(self, script):
        """Run custom JS in browser"""
```

### 3.3 Integrate DevTools with Vision Analysis
**File**: `/home/thedoc/metagpt/OpenManus/app/screenshot_manager.py`

**Tasks**:
- [ ] Add DevTools client instance
- [ ] Cross-reference visual analysis with DOM data
- [ ] Validate element indices
- [ ] Enhance prompts with structural data

**Enhancement**:
```python
async def analyze_with_context(self, screenshot, devtools_data):
    """
    Analyze screenshot with DevTools context
    
    Returns:
        Combined visual + structural analysis
    """
```

---

## 🚧 **PHASE 4: Frontend Browser Tab Updates**

### 4.1 Update BrowserTab.jsx
**File**: `/home/thedoc/metagpt/manus_ui_frontend/src/components/BrowserTab.jsx`

**Tasks**:
- [ ] Fetch VNC URL from backend on mount
- [ ] Handle VNC connection errors
- [ ] Add loading state while container starts
- [ ] Add reconnection logic
- [ ] Display connection status
- [ ] Add browser controls (if needed)

**Component Structure**:
```jsx
const [vncUrl, setVncUrl] = useState(null);
const [status, setStatus] = useState('starting');

useEffect(() => {
  // Fetch VNC URL from backend
  fetch('/api/browser/vnc-url')
    .then(res => res.json())
    .then(data => setVncUrl(data.url));
}, []);

return vncUrl ? (
  <VncScreen url={vncUrl} />
) : (
  <LoadingSpinner />
);
```

### 4.2 Add Browser Status Indicator
**Tasks**:
- [ ] Show "Starting browser..." state
- [ ] Show "Connected" with green indicator
- [ ] Show "Disconnected" with reconnect button
- [ ] Display current URL from browser
- [ ] Show element count from DevTools

---

## 🚧 **PHASE 5: Agent Integration**

### 5.1 Update Agent Workflow
**File**: `/home/thedoc/metagpt/OpenManus/app/agent/manus.py` or similar

**Tasks**:
- [ ] Add browser tool to agent tools list
- [ ] Create browser research prompts
- [ ] Implement multi-source decision making
- [ ] Add vision analysis interpretation
- [ ] Add DevTools data interpretation
- [ ] Create browser action planning

**Workflow**:
```python
async def research_web(self, query):
    # 1. Navigate to URL
    await browser.go_to_url(url)
    
    # 2. Get all three data sources
    screenshot = await browser.screenshot()
    visual = await qwen3vl.analyze(screenshot)
    dom = await devtools.get_dom()
    console = await devtools.get_console_logs()
    
    # 3. Agent decides next action
    action = await deepseek.plan_action(visual, dom, console)
    
    # 4. Execute
    await browser.execute(action)
```

### 5.2 Create Browser Research Prompts
**File**: `/home/thedoc/metagpt/OpenManus/app/prompt/browser_research.py`

**Tasks**:
- [ ] Vision analysis prompts for qwen3-vl
- [ ] Action planning prompts for DeepSeek
- [ ] Element validation prompts
- [ ] Error recovery prompts
- [ ] Data extraction prompts

---

## 🚧 **PHASE 6: Testing & Optimization**

### 6.1 Create Test Suite
**File**: `/home/thedoc/metagpt/tests/test_browser_integration.py`

**Tasks**:
- [ ] Test Docker browser startup
- [ ] Test VNC connection
- [ ] Test Rango extension loading
- [ ] Test browser-use actions
- [ ] Test vision analysis
- [ ] Test DevTools data capture
- [ ] Test agent end-to-end workflow
- [ ] Test error recovery

### 6.2 Performance Optimization
**Tasks**:
- [ ] Optimize screenshot frequency
- [ ] Implement smart caching (don't re-analyze identical pages)
- [ ] Optimize Docker image size
- [ ] Test on 4070 Ti - monitor VRAM usage
- [ ] Benchmark agent speed (compare to manual)
- [ ] Profile parallel model execution

### 6.3 Create Demo Scenarios
**File**: `/home/thedoc/metagpt/examples/browser_demos/`

**Tasks**:
- [ ] Simple search demo (Google query)
- [ ] Form filling demo (login page)
- [ ] E-commerce demo (find product, add to cart)
- [ ] Research demo (gather information from multiple pages)
- [ ] Complex workflow demo (multi-step process)

---

## 🚧 **PHASE 7: Documentation**

### 7.1 Update README
**Tasks**:
- [ ] Add browser setup instructions
- [ ] Document Rango extension configuration
- [ ] Document DevTools MCP setup
- [ ] Add troubleshooting section
- [ ] Add demo videos/GIFs

### 7.2 Create Architecture Diagram
**Tasks**:
- [ ] Visual system architecture
- [ ] Data flow diagrams
- [ ] Component interaction diagram
- [ ] Deployment diagram

### 7.3 API Documentation
**Tasks**:
- [ ] Document all browser endpoints
- [ ] Document vision analysis API
- [ ] Document DevTools client methods
- [ ] Provide curl examples

---

## 📋 **DEPENDENCIES TO INSTALL**

### Docker Image:
```bash
mcr.microsoft.com/playwright:v1.56.1-noble
x11vnc
xvfb
websockify
```

### Python Packages:
```bash
browser-use~=0.1.40
playwright~=1.51.0
chrome-devtools-protocol
ollama  # for qwen3-vl
```

### Extensions:
```bash
Rango for Chromium
https://github.com/david-tejada/rango/releases
```

---

## 🎯 **SUCCESS CRITERIA**

### Minimum Viable Product (MVP):
- [ ] Docker browser starts with VNC
- [ ] Rango extension shows numbered labels
- [ ] Frontend displays live VNC stream
- [ ] Agent can navigate, click, type
- [ ] Screenshots are captured and analyzed
- [ ] Vision model identifies elements correctly

### Full Feature Set:
- [ ] DevTools MCP provides DOM/Network/Console data
- [ ] Triple-intelligence system (Visual + Structural + Automation)
- [ ] Agent successfully completes multi-step workflows
- [ ] Error detection and recovery working
- [ ] Performance optimized for 4070 Ti
- [ ] Clean UI/UX with status indicators

---

## 🚀 **ESTIMATED TIMELINE**

- **Phase 1** (Docker Setup): 4-6 hours
- **Phase 2** (Backend Integration): 6-8 hours  
- **Phase 3** (DevTools MCP): 4-6 hours
- **Phase 4** (Frontend Updates): 2-3 hours
- **Phase 5** (Agent Integration): 4-6 hours
- **Phase 6** (Testing): 4-6 hours
- **Phase 7** (Documentation): 2-3 hours

**Total: 26-38 hours** (3-5 days of focused work)

---

## 📝 **NOTES**

### Current State:
- Terminal: ✅ Working
- Editor: ✅ Working  
- Browser: ⏳ In Progress
- Vision: ✅ Foundation ready
- Multi-LLM: ✅ Router configured

### Hardware Optimizations:
- Run qwen3-vl, qwen2.5-coder, Linux-Buster in parallel
- Total VRAM usage: ~13GB / 16GB available
- 3GB headroom for inference
- i9 cores handle parallel Python processes

### Future Enhancements:
- [ ] Multiple browser tabs
- [ ] Browser session persistence
- [ ] Cookie/localStorage management
- [ ] Proxy support
- [ ] Mobile viewport emulation
- [ ] Screenshot comparison (diff detection)
- [ ] Automated testing mode

---

## 🆘 **TROUBLESHOOTING CHECKLIST**

### If VNC Not Connecting:
- [ ] Check Docker port mapping
- [ ] Verify websockify is running
- [ ] Check firewall rules
- [ ] Verify X server is running

### If Rango Not Loading:
- [ ] Check extension path in Docker
- [ ] Verify Chromium flags
- [ ] Check extension permissions
- [ ] Try different Rango version

### If Vision Analysis Fails:
- [ ] Verify qwen3-vl model loaded in Ollama
- [ ] Check screenshot format (PNG/JPEG)
- [ ] Verify base64 encoding
- [ ] Check Ollama connectivity

### If DevTools Not Responding:
- [ ] Check port 9222 accessibility
- [ ] Verify Chrome started with --remote-debugging-port
- [ ] Check CDP connection
- [ ] Restart browser container

---

**END OF IMPLEMENTATION PLAN**

Generated: 2025-10-31
Last Updated: 2025-10-31
